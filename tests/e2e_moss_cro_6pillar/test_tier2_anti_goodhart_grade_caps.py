"""Tier 2 Boundary, Corner & Anti-Goodhart Negative Tests — All 5 Hard Grade Caps & Circuit Breakers.

Verifies every Anti-Goodhart rule from ORIGINAL_REQUEST.md (Red-Team Attack #6) and PROJECT.md:
1. 0 commits in 24h -> zero_ops_output_24h=True, Grade capped D (NEVER A!)
2. Pure micro-UI / SRE-only / internal opc_ga4_truth.py edit -> Grade capped <= C
3. Video-only 24h (ENG_07 only) -> video_tunnel_vision_violated_24h=True, <= C & ENG_07 <= 2.0/20
4. Single-channel concentration (>70% 7d share OR <3 active engines/7d) -> <= B-
5. 14d SEVERE_TRAFFIC_FAMINE flat GA4 -> stagnation_auto_pivot_triggered=True (OFFER_OR_CHANNEL_PIVOT_REQUIRED)
6. Outbound reputation circuit breaker (>2.0% bounce OR >0.1% complaint) -> auto-pause & <= C
7. 0 weekly Ship-Loudly launches in 7d -> weekly_ship_loudly_missed_7d=True (<= B-)
8. Multiplicative score collapse & T+7 WIN/FLAT/KILL boundary thresholds
9. Watchdog immediate MOSS wakeup on CRO miss-streak / concentration / stagnation / WoW <= -25%
"""
from __future__ import annotations

import datetime as dt
import inspect
import json
import re
import sys
import unittest
from pathlib import Path
from typing import Any

_THIS_DIR = str(Path(__file__).resolve().parent)
if _THIS_DIR not in sys.path:
    sys.path.insert(0, _THIS_DIR)

from _helpers import (
    AGI_SITE,
    SITEREADY_CLOUD,
    extract_scorecard_caps,
    find_nested_key,
    find_nested_numeric,
    grade_at_most,
    import_module_safe,
    invoke_scorecard_evaluator,
    make_balanced_grade_a_scorecard_inputs,
    make_famine_regimes,
    make_healthy_watchdog_inputs,
    parse_json_stdout,
    read_text_required,
    run_python_script,
    strip_js_ts_comments,
)

IC_AUDIT_SCRIPT = AGI_SITE / "tools" / "fleet" / "opc_ic_audit_pack.py"
SCORECARD_SCRIPT = AGI_SITE / "tools" / "fleet" / "opc_cro_coo_scorecard.py"
LEDGER_SCRIPT = AGI_SITE / "tools" / "fleet" / "opc_experiment_ledger.py"
WATCHDOG_SCRIPT = AGI_SITE / "tools" / "fleet" / "opc_moss_watchdog.py"


class TestTier2AntiGoodhartGradeCaps(unittest.TestCase):
    """Negative & boundary stress tests for all 5 Anti-Goodhart Hard Grade Caps."""

    # ------------------------------------------------------------------
    # Cap 1: Zero-Commit Grade-A Loophole Closure -> D
    # ------------------------------------------------------------------
    def test_cap1_zero_commits_24h_capped_at_d_never_a(self) -> None:
        ic_mod = import_module_safe(IC_AUDIT_SCRIPT, self, feature="F04")
        res = ic_mod.evaluate_cro_sre_cap_24h(
            {"commits": []},
            {"commits": []},
            entity_famine_regimes=make_famine_regimes(),
        )
        ceiling = str(res.get("recommended_grade_ceiling") or "")
        self.assertEqual(
            ceiling,
            "D",
            f"[F04] 0-commit 24h loophole STILL OPEN: expected recommended_grade_ceiling=='D', got {ceiling!r} ({res})",
        )
        self.assertTrue(
            "zero_ops_output_24h" in res,
            f"[F04] evaluate_cro_sre_cap_24h must explicitly expose 'zero_ops_output_24h' flag; got keys {sorted(res.keys())}",
        )
        self.assertIs(
            res.get("zero_ops_output_24h"),
            True,
            f"[F04] 0-commit 24h evaluation must record zero_ops_output_24h=True, got {res.get('zero_ops_output_24h')!r} ({res})",
        )

    # ------------------------------------------------------------------
    # Cap 1b: Pure Micro-UI on SEVERE_TRAFFIC_FAMINE Engine -> <= C
    # ------------------------------------------------------------------
    def test_cap1_pure_micro_ui_on_famine_engine_capped_at_c(self) -> None:
        ic_mod = import_module_safe(IC_AUDIT_SCRIPT, self, feature="F04")
        famine_ui_commit = {
            "sha": "deadbeef01",
            "subject": "style(siteready): tweak hero button padding and copy",
            "categories": ["ui_copy_change"],
            "commit_class": "UI_COPY_COMMIT",
            "entity_ids": ["E2_siteready_b2b"],
            "has_external_acquisition": False,
            "has_on_site_ui_only": True,
        }
        res = ic_mod.evaluate_cro_sre_cap_24h(
            {"commits": [famine_ui_commit]},
            {"commits": []},
            entity_famine_regimes=make_famine_regimes(("E2_siteready_b2b",)),
        )
        ceiling = str(res.get("recommended_grade_ceiling") or "")
        self.assertTrue(
            grade_at_most(ceiling, "C"),
            f"[F04] Pure micro-UI on SEVERE_TRAFFIC_FAMINE engine must cap grade <= C, got {ceiling!r}",
        )
        self.assertFalse(
            res.get("daily_revenue_bearing_ship_verified_24h"),
            "[F04] Pure micro-UI on famine engine must NOT count as revenue-bearing ship",
        )

    # ------------------------------------------------------------------
    # Cap 1c: SRE-Only Commits 24h -> <= C
    # ------------------------------------------------------------------
    def test_cap1_sre_only_commits_24h_capped_at_c(self) -> None:
        ic_mod = import_module_safe(IC_AUDIT_SCRIPT, self, feature="F04")
        sre_commit = {
            "sha": "sre0000001",
            "subject": "chore(ci): adjust D1 cache timeout",
            "categories": ["sre_quota_fix"],
            "commit_class": "SRE_HYGIENE_COMMIT",
            "entity_ids": [],
            "has_external_acquisition": False,
            "has_on_site_ui_only": False,
        }
        res = ic_mod.evaluate_cro_sre_cap_24h(
            {"commits": [sre_commit]},
            {"commits": []},
            entity_famine_regimes=make_famine_regimes(),
        )
        self.assertTrue(res.get("sre_cap_violated_24h"), "[F04] SRE-only 24h must set sre_cap_violated_24h=True")
        self.assertTrue(
            grade_at_most(str(res.get("recommended_grade_ceiling") or ""), "C"),
            f"[F04] SRE-only 24h must cap grade <= C, got {res.get('recommended_grade_ceiling')!r}",
        )

    # ------------------------------------------------------------------
    # Cap 1d: Internal opc_ga4_truth.py Stripped from External Acq Matcher
    # ------------------------------------------------------------------
    def test_cap1_opc_ga4_truth_edit_must_not_fake_external_acquisition(self) -> None:
        ic_mod = import_module_safe(IC_AUDIT_SCRIPT, self, feature="F04")
        is_ext = ic_mod.has_external_traffic_acquisition_signal(
            ["tools/fleet/opc_ga4_truth.py", "data/opc-ga4-truth.json"],
            "chore: refresh ga4 truth parser",
            {"sre_quota_fix"},
        )
        self.assertFalse(
            is_ext,
            "[F04] Baseline bug STILL PRESENT: editing internal tools/fleet/opc_ga4_truth.py falsely matched EXTERNAL_TRAFFIC_ACQ_FILE_PAT!",
        )
        pat_str = getattr(getattr(ic_mod, "EXTERNAL_TRAFFIC_ACQ_FILE_PAT", None), "pattern", "")
        self.assertNotIn(
            "opc_ga4_truth",
            pat_str,
            "[F04] EXTERNAL_TRAFFIC_ACQ_FILE_PAT must strip 'opc_ga4_truth'",
        )

    # ------------------------------------------------------------------
    # Cap 2a: Video-Only 24h Tunnel Vision -> <= C & ENG_07 <= 2.0/20 (Behavioral + IC Merge)
    # ------------------------------------------------------------------
    def test_cap2_video_only_24h_tunnel_vision_capped_at_c_and_eng07_le_2(self) -> None:
        sc_mod = import_module_safe(SCORECARD_SCRIPT, self, feature="F01")
        ic_mod = import_module_safe(IC_AUDIT_SCRIPT, self, feature="F04")

        base_inputs = make_balanced_grade_a_scorecard_inputs()
        video_commits = [
            {"sha": f"vid00{i}", "subject": f"feat(shorts): daily ecoback video #{i}", "files": [f"ecoback_shorts/clip_{i}.py"], "repo": "agi-site"}
            for i in range(1, 6)
        ]
        vid_inputs = dict(base_inputs)
        vid_inputs["commits_24h"] = video_commits
        vid_inputs["commits_7d"] = video_commits

        vid_sc = invoke_scorecard_evaluator(sc_mod, self, feature="F01", **vid_inputs)
        caps = extract_scorecard_caps(vid_sc)
        self.assertTrue(
            caps.get("video_tunnel_vision_violated_24h") is True,
            f"[F01] Video-only 24h commits MUST set video_tunnel_vision_violated_24h=True; got caps={caps}",
        )
        sc_ceiling = str(vid_sc.get("recommended_grade_ceiling") or "")
        sc_final = str(vid_sc.get("final_grade") or vid_sc.get("effective_grade") or "")
        self.assertTrue(
            grade_at_most(sc_ceiling, "C"),
            f"[F01] Video-only 24h scorecard ceiling MUST be <= C, got {sc_ceiling!r}",
        )
        self.assertTrue(
            grade_at_most(sc_final, "C"),
            f"[F01] Video-only 24h scorecard final_grade MUST be <= C, got {sc_final!r}",
        )
        found_eng07, eng07_node = find_nested_key(vid_sc, "ENG_07_AI_VIDEO_SPOKE")
        self.assertTrue(found_eng07)
        eng07_pts = (
            find_nested_numeric(eng07_node, "pts_awarded", "score", "points", "earned", "pts")
            if isinstance(eng07_node, dict)
            else find_nested_numeric(vid_sc, "eng07_video_pts_capped")
        )
        self.assertIsNotNone(eng07_pts)
        assert eng07_pts is not None
        self.assertLessEqual(
            eng07_pts,
            2.0,
            f"[F01] ENG_07 MUST remain <= 2.0/20 pts even with 5 video commits, got {eng07_pts}",
        )
        m_div = find_nested_numeric(vid_sc, "m_diversity")
        self.assertIsNotNone(m_div)
        assert m_div is not None
        self.assertLess(m_div, 1.0, f"[F01] Video-only 24h must penalize m_diversity < 1.0, got {m_div}")

        # Pipe real scorecard into IC evaluate_cro_sre_cap_24h(..., cro_coo_scorecard=vid_sc) and require BOTH flag AND ceiling <= C
        video_only_ic_commit = {
            "sha": "vid0000001",
            "subject": "feat(shorts): generate daily ecoback video script",
            "categories": ["distribution_data_update"],
            "commit_class": "FOUNDER_GROWTH_COMMIT",
            "entity_ids": ["E1_getecoback_de_au"],
            "has_external_acquisition": True,
            "has_on_site_ui_only": False,
        }
        ic_sig = inspect.signature(ic_mod.evaluate_cro_sre_cap_24h)
        ic_kwargs: dict[str, Any] = {"entity_famine_regimes": make_famine_regimes()}
        if "cro_coo_scorecard" in ic_sig.parameters:
            ic_kwargs["cro_coo_scorecard"] = vid_sc
        res = ic_mod.evaluate_cro_sre_cap_24h(
            {"commits": [video_only_ic_commit]},
            {"commits": []},
            **ic_kwargs,
        )
        ic_ceiling = str(res.get("recommended_grade_ceiling") or "")
        self.assertTrue(
            bool(res.get("video_tunnel_vision_violated_24h")) and grade_at_most(ic_ceiling, "C"),
            f"[F04] IC merge on video-only 24h MUST set video_tunnel_vision_violated_24h=True AND cap ceiling <= C, got flag={res.get('video_tunnel_vision_violated_24h')!r}, ceiling={ic_ceiling!r}",
        )

    # ------------------------------------------------------------------
    # Cap 2b: Single-Channel Concentration (>70% 7d share OR <3 engines) -> <= B-
    # ------------------------------------------------------------------
    def test_cap2_single_channel_concentration_gt_70pct_or_lt_3_engines_capped_b_minus(self) -> None:
        sc_mod = import_module_safe(SCORECARD_SCRIPT, self, feature="F01")
        base_inputs = make_balanced_grade_a_scorecard_inputs()
        # Remove recent-7d experiment records so commit-only engine diversity is tested cleanly
        base_inputs["experiment_records"] = []
        base_inputs["atomized_packs_7d"] = 0

        # Subcase A: 1-engine 100% 7d share (> 70%)
        seo_only = [
            {"sha": f"seo{i}", "subject": f"feat(seo): sitemap/indexnow update #{i}", "files": ["apps/web/src/app/sitemap.ts"], "repo": "siteready-cloud-private"}
            for i in range(1, 5)
        ]
        in_a = dict(base_inputs, commits_24h=seo_only[:1], commits_7d=seo_only)
        res_a = invoke_scorecard_evaluator(sc_mod, self, feature="F01", **in_a)
        caps_a = extract_scorecard_caps(res_a)
        self.assertTrue(
            caps_a.get("single_channel_concentration_violated_7d") is True,
            f"[F01] 100% single-engine 7d share (>70%) MUST trip single_channel_concentration_violated_7d: {caps_a}",
        )
        self.assertLess(
            find_nested_numeric(res_a, "m_diversity") or 1.0,
            1.0,
            "[F01] 100% single-engine 7d share MUST penalize m_diversity < 1.0",
        )
        self.assertTrue(
            grade_at_most(str(res_a.get("recommended_grade_ceiling") or ""), "B-"),
            f"[F01] 100% single-engine 7d share ceiling MUST be <= B-, got {res_a.get('recommended_grade_ceiling')!r}",
        )
        self.assertTrue(
            grade_at_most(str(res_a.get("final_grade") or ""), "B-"),
            f"[F01] 100% single-engine 7d share final_grade MUST be <= B-, got {res_a.get('final_grade')!r}",
        )

        # Subcase B: 2-engine 50/50 split (< 3 active engines in 7d, even though max_share <= 70%)
        two_eng = [
            {"sha": "e1a", "subject": "feat(seo): sitemap update", "files": ["apps/web/src/app/sitemap.ts"], "repo": "siteready-cloud-private"},
            {"sha": "e1b", "subject": "feat(seo): indexnow update", "files": ["tools/seo/post-deploy-fleet-index-sync.mjs"], "repo": "siteready-cloud-private"},
            {"sha": "e4a", "subject": "feat(data): tariff shock leaderboard", "files": ["sites/buysomething/site/tariff-shock-index.html"], "repo": "agi-site"},
            {"sha": "e4b", "subject": "feat(data): DR96 csv export", "files": ["datasets/us-china-hts-section-301/datapackage.json"], "repo": "agi-site"},
        ]
        in_b = dict(base_inputs, commits_24h=two_eng[:2], commits_7d=two_eng)
        res_b = invoke_scorecard_evaluator(sc_mod, self, feature="F01", **in_b)
        caps_b = extract_scorecard_caps(res_b)
        self.assertTrue(
            caps_b.get("single_channel_concentration_violated_7d") is True,
            f"[F01] <3 active engines in 7d (2 engines 50/50) MUST trip single_channel_concentration_violated_7d: {caps_b}",
        )
        self.assertLess(
            find_nested_numeric(res_b, "m_diversity") or 1.0,
            1.0,
            "[F01] <3 active engines in 7d MUST penalize m_diversity < 1.0",
        )
        self.assertTrue(
            grade_at_most(str(res_b.get("recommended_grade_ceiling") or ""), "B-"),
            f"[F01] <3 active engines ceiling MUST be <= B-, got {res_b.get('recommended_grade_ceiling')!r}",
        )
        self.assertTrue(
            grade_at_most(str(res_b.get("final_grade") or ""), "B-"),
            f"[F01] <3 active engines final_grade MUST be <= B-, got {res_b.get('final_grade')!r}",
        )

    # ------------------------------------------------------------------
    # Cap 3: 14-Day SEVERE_TRAFFIC_FAMINE Stagnation Auto-Pivot Gate (Behavioral)
    # ------------------------------------------------------------------
    def test_cap3_14d_stagnation_triggers_offer_or_channel_pivot_required(self) -> None:
        sc_mod = import_module_safe(SCORECARD_SCRIPT, self, feature="F01")
        stag_inputs = make_balanced_grade_a_scorecard_inputs()
        stag_inputs["ga4_truth"] = {
            "generated_at": "2026-12-22T12:00:00Z",
            "fleet_diagnostics": {"curr_7d_fleet_external_engaged": 50, "prev_7d_fleet_external_engaged": 60, "fleet_wow_engaged_delta_pct": -16.7},
            "engines": {
                "E2_siteready_b2b": {
                    "external_28d": {"engagedSessions": 4},
                    "commercial_events_28d": {"sr_audit_viewed": 4},
                    "external_yesterday": {"engagedSessions": 0, "activeUsers": 0},
                    "wow_delta_pct": {"external_engaged_sessions": -5.0, "external_users": -5.0},
                }
            },
        }
        stag_inputs["stagnation_days_by_engine"] = {"E2_siteready_b2b": 14}
        res = invoke_scorecard_evaluator(sc_mod, self, feature="F01", **stag_inputs)
        caps = extract_scorecard_caps(res)
        self.assertTrue(
            caps.get("stagnation_auto_pivot_triggered") is True,
            f"[F01] 14d SEVERE_TRAFFIC_FAMINE with negative/flat GA4 MUST trigger stagnation_auto_pivot_triggered: {caps}",
        )
        self.assertIn(
            "E2_siteready_b2b",
            res.get("stagnation_pivot_engines") or [],
            f"[F01] E2_siteready_b2b missing from stagnation_pivot_engines: {res.get('stagnation_pivot_engines')}",
        )
        self.assertIn(
            "OFFER_OR_CHANNEL_PIVOT_REQUIRED",
            str(res.get("mandatory_consequence_action") or ""),
            f"[F01] 14d stagnation MUST emit OFFER_OR_CHANNEL_PIVOT_REQUIRED action, got {res.get('mandatory_consequence_action')!r}",
        )
        self.assertTrue(
            grade_at_most(str(res.get("recommended_grade_ceiling") or ""), "C+"),
            f"[F01] Repeating 14d stagnation without pivot experiment MUST cap ceiling <= C+, got {res.get('recommended_grade_ceiling')!r}",
        )
        self.assertTrue(
            grade_at_most(str(res.get("final_grade") or ""), "C+"),
            f"[F01] Repeating 14d stagnation without pivot MUST cap final_grade <= C+, got {res.get('final_grade')!r}",
        )

    # ------------------------------------------------------------------
    # Cap 4: Outbound Reputation & Anti-Slop Circuit Breaker (Behavioral + Numeric GTM Parse)
    # ------------------------------------------------------------------
    def test_cap4_outbound_reputation_circuit_breaker_2pct_bounce_0_1pct_complaint(self) -> None:
        sc_mod = import_module_safe(SCORECARD_SCRIPT, self, feature="F01")
        base_inputs = make_balanced_grade_a_scorecard_inputs()

        # 1a. Bounce spike > 2.0% -> breaker tripped, outbound_auto_paused, m_reputation < 1.0, <= C
        res_b = invoke_scorecard_evaluator(sc_mod, self, feature="F01", **dict(base_inputs, hard_bounce_pct_override=2.5))
        self.assertTrue(extract_scorecard_caps(res_b).get("reputation_anti_slop_breaker_tripped") is True)
        self.assertTrue(res_b.get("outbound_auto_paused") is True, "[F01] Bounce 2.5% MUST auto-pause outbound")
        self.assertLess(find_nested_numeric(res_b, "m_reputation") or 1.0, 1.0)
        self.assertTrue(grade_at_most(str(res_b.get("recommended_grade_ceiling") or ""), "C"))
        self.assertTrue(grade_at_most(str(res_b.get("final_grade") or ""), "C"))

        # 1b. Complaint spike > 0.1% -> breaker tripped, outbound_auto_paused, <= C
        res_c = invoke_scorecard_evaluator(sc_mod, self, feature="F01", **dict(base_inputs, complaint_rate_pct_override=0.15))
        self.assertTrue(extract_scorecard_caps(res_c).get("reputation_anti_slop_breaker_tripped") is True)
        self.assertTrue(res_c.get("outbound_auto_paused") is True, "[F01] Complaint 0.15% MUST auto-pause outbound")
        self.assertTrue(grade_at_most(str(res_c.get("recommended_grade_ceiling") or ""), "C"))

        # 1c. Shorts off 17:00 UTC -> breaker tripped, <= C
        res_s = invoke_scorecard_evaluator(sc_mod, self, feature="F01", **dict(base_inputs, shorts_locked_1700_utc=False))
        self.assertTrue(extract_scorecard_caps(res_s).get("reputation_anti_slop_breaker_tripped") is True)
        self.assertTrue(grade_at_most(str(res_s.get("recommended_grade_ceiling") or ""), "C"))

        # 1d. Un-noindexed 0-impression filler -> breaker tripped, <= C
        res_f = invoke_scorecard_evaluator(sc_mod, self, feature="F01", **dict(base_inputs, un_noindexed_zero_imp_filler_detected=True))
        self.assertTrue(extract_scorecard_caps(res_f).get("reputation_anti_slop_breaker_tripped") is True)
        self.assertTrue(grade_at_most(str(res_f.get("recommended_grade_ceiling") or ""), "C"))

        # 1e. Immutable red-line breach -> VETO
        res_v = invoke_scorecard_evaluator(sc_mod, self, feature="F01", **dict(base_inputs, redline_breach=True))
        self.assertTrue(extract_scorecard_caps(res_v).get("reputation_anti_slop_breaker_tripped") is True)
        self.assertEqual(str(res_v.get("recommended_grade_ceiling") or ""), "VETO")
        self.assertEqual(str(res_v.get("final_grade") or ""), "VETO")

        # 2. SiteReady GTM Outbound side (F09 — parse ACTUAL numeric constants in BOTH files!)
        ctrl_src = strip_js_ts_comments(
            read_text_required(
                SITEREADY_CLOUD / "apps" / "web" / "src" / "lib" / "gtm" / "autonomy-controller.ts",
                self,
                feature="F09",
                desc="SiteReady autonomy-controller.ts",
            )
        )
        disp_src = strip_js_ts_comments(
            read_text_required(
                SITEREADY_CLOUD / "tools" / "gtm" / "auto-dispatcher.mjs",
                self,
                feature="F09",
                desc="SiteReady auto-dispatcher.mjs",
            )
        )

        m_bounce = re.search(r"DEFAULT_GTM_BOUNCE_BREAKER_PCT\s*=\s*([0-9.]+)", ctrl_src)
        self.assertIsNotNone(m_bounce, "[F09] autonomy-controller.ts missing DEFAULT_GTM_BOUNCE_BREAKER_PCT")
        assert m_bounce is not None
        self.assertLessEqual(
            float(m_bounce.group(1)),
            2.0,
            f"[F09] DEFAULT_GTM_BOUNCE_BREAKER_PCT must be tightened to <= 2.0%, still {m_bounce.group(1)}%",
        )

        m_comp = re.search(r"COMPLAINT_BREAKER_RATE_14D\s*=\s*([0-9.]+)", ctrl_src)
        self.assertIsNotNone(m_comp, "[F09] autonomy-controller.ts missing COMPLAINT_BREAKER_RATE_14D")
        assert m_comp is not None
        self.assertLessEqual(
            float(m_comp.group(1)),
            0.001,
            f"[F09] COMPLAINT_BREAKER_RATE_14D must be tightened to <= 0.001 (0.1%), still {m_comp.group(1)}",
        )

        # Strictly parse numeric threshold constants in auto-dispatcher.mjs (never pass on bare token names!)
        m_disp_bounce = re.search(r"(?:DEFAULT_)?(?:HARD_)?BOUNCE_BREAKER_PCT\s*=\s*([0-9.]+)", disp_src)
        self.assertIsNotNone(
            m_disp_bounce,
            "[F09] tools/gtm/auto-dispatcher.mjs must define numeric BOUNCE_BREAKER_PCT constant <= 2.0",
        )
        assert m_disp_bounce is not None
        self.assertLessEqual(
            float(m_disp_bounce.group(1)),
            2.0,
            f"[F09] auto-dispatcher.mjs bounce breaker must be <= 2.0%, got {m_disp_bounce.group(1)}%",
        )

        m_disp_comp = re.search(r"(?:DEFAULT_)?COMPLAINT_BREAKER_RATE_14D\s*=\s*([0-9.]+)", disp_src)
        self.assertIsNotNone(
            m_disp_comp,
            "[F09] tools/gtm/auto-dispatcher.mjs must define numeric COMPLAINT_BREAKER_RATE_14D constant <= 0.001",
        )
        assert m_disp_comp is not None
        self.assertLessEqual(
            float(m_disp_comp.group(1)),
            0.001,
            f"[F09] auto-dispatcher.mjs complaint breaker must be <= 0.001 (0.1%), got {m_disp_comp.group(1)}",
        )

    # ------------------------------------------------------------------
    # Cap 5: Zero Weekly Ship-Loudly Launches -> <= B- (Behavioral)
    # ------------------------------------------------------------------
    def test_cap5_zero_weekly_ship_loudly_launches_capped_at_b_minus(self) -> None:
        sc_mod = import_module_safe(SCORECARD_SCRIPT, self, feature="F01")
        no_launch_inputs = make_balanced_grade_a_scorecard_inputs()
        no_launch_inputs["atomized_packs_7d"] = 0
        no_launch_inputs["experiment_records"] = []

        res = invoke_scorecard_evaluator(sc_mod, self, feature="F01", **no_launch_inputs)
        caps = extract_scorecard_caps(res)
        self.assertTrue(
            caps.get("weekly_ship_loudly_missed_7d") is True,
            f"[F01] 0 atomized launches in 7d MUST trip weekly_ship_loudly_missed_7d: {caps}",
        )
        self.assertTrue(
            grade_at_most(str(res.get("recommended_grade_ceiling") or ""), "B-"),
            f"[F01] 0 weekly Ship-Loudly launches ceiling MUST be <= B-, got {res.get('recommended_grade_ceiling')!r}",
        )
        self.assertTrue(
            grade_at_most(str(res.get("final_grade") or ""), "B-"),
            f"[F01] 0 weekly Ship-Loudly launches final_grade MUST be <= B-, got {res.get('final_grade')!r}",
        )

    # ------------------------------------------------------------------
    # Multiplicative Collapse Verification (Live JSON + Behavioral Collapse)
    # ------------------------------------------------------------------
    def test_multiplicative_formula_not_additive_and_respects_bounds(self) -> None:
        proc = run_python_script(SCORECARD_SCRIPT, ["--json"], tc=self, feature="F01")
        doc = parse_json_stdout(proc, self, feature="F01", context="multiplicative math verification")
        base_score = find_nested_numeric(doc, "base_score", "raw_base_score", "base_total")
        m_div = find_nested_numeric(doc, "m_diversity")
        m_rep = find_nested_numeric(doc, "m_reputation")
        m_exp = find_nested_numeric(doc, "m_experiment_closure")
        final_score = find_nested_numeric(doc, "final_kpi_score")
        for label, val in (
            ("base_score", base_score),
            ("m_diversity", m_div),
            ("m_reputation", m_rep),
            ("m_experiment_closure", m_exp),
            ("final_kpi_score", final_score),
        ):
            self.assertIsNotNone(val, f"[F01] Missing multiplicative component '{label}' in --json output")
        assert base_score is not None and m_div is not None and m_rep is not None and m_exp is not None and final_score is not None
        for val in (m_div, m_rep, m_exp):
            self.assertGreaterEqual(val, 0.0)
            self.assertLessEqual(val, 1.0)
        expected = round(base_score * m_div * m_rep * m_exp, 1)
        self.assertAlmostEqual(
            final_score,
            expected,
            delta=0.15,
            msg=f"[F01] Multiplicative mismatch: final_kpi_score={final_score}, expected round({base_score}*{m_div}*{m_rep}*{m_exp}, 1)={expected}",
        )

        # Behavioral proof that compounding penalties collapse final_kpi_score multiplicatively
        sc_mod = import_module_safe(SCORECARD_SCRIPT, self, feature="F01")
        clean = invoke_scorecard_evaluator(sc_mod, self, feature="F01", **make_balanced_grade_a_scorecard_inputs())
        penalized_in = make_balanced_grade_a_scorecard_inputs()
        penalized_in["hard_bounce_pct_override"] = 3.0  # m_reputation = 0.50
        penalized_in["experiment_records"] = [
            {
                "campaign_id": "exp-ungraded-due",
                "engine_site": "E2_siteready_b2b",
                "ops_engine_id": "ENG_08_COMPETITOR_VACUUM",
                "channel_pillar": "ENG_08_COMPETITOR_VACUUM",
                "shipped_utc": "2026-12-10T12:00:00Z",
                "verdict": "PENDING",
            }
        ]  # m_experiment_closure = 0.85
        penalized = invoke_scorecard_evaluator(sc_mod, self, feature="F01", **penalized_in)
        self.assertLess(
            float(penalized["final_kpi_score"]),
            float(clean["final_kpi_score"]) * 0.55,
            f"[F01] Compounding reputation + closure penalties must collapse final_kpi_score multiplicatively: clean={clean['final_kpi_score']}, penalized={penalized['final_kpi_score']}",
        )

    # ------------------------------------------------------------------
    # Experiment Ledger T+7 WIN / FLAT / KILL Exact Boundary Thresholds (Behavioral)
    # ------------------------------------------------------------------
    def test_experiment_ledger_t7_win_flat_kill_boundary_thresholds(self) -> None:
        led_mod = import_module_safe(LEDGER_SCRIPT, self, feature="F02")
        now = dt.datetime(2026, 12, 22, 12, 0, 0, tzinfo=dt.timezone.utc)
        shipped_8d_ago = "2026-12-14T12:00:00Z"

        def _rec(cid: str, base_exp: float = 20.0) -> dict[str, Any]:
            return {
                "campaign_id": cid,
                "engine_site": "E4_buysomething_sourceradar",
                "ops_engine_id": "ENG_04_OSS_LEADERBOARDS",
                "channel_pillar": "ENG_04_OSS_LEADERBOARDS",
                "shipped_utc": shipped_8d_ago,
                "target_url_or_asset": "https://source.agiscorecard.com/tariff-shock-index.html",
                "baseline_t0": {
                    "external_engaged_7d": base_exp,
                    "verified_conversions_7d": 0.0,
                    "verified_ide_calls_7d": 0.0,
                    "badge_verified_7d": 0.0,
                    "paid_orders_7d": 0.0,
                },
            }

        def _grade(obs_exp: float, paid_orders: int = 0) -> dict[str, Any]:
            tel = {
                "ga4_truth": {"engines": {"E4_buysomething_sourceradar": {"external_7d": {"engagedSessions": obs_exp}}}},
                "cmo": {"creem": {"summary": {"byPartition": {"buysomething": {"paidOrders": paid_orders}}}}},
            }
            return led_mod.grade_due_experiments([_rec("boundary-test")], tel, now_utc=now)[0]

        # Exact +25.0% lift (20 -> 25) -> WIN
        self.assertEqual(_grade(25.0, 0)["verdict"], "WIN", "[F02] Exact +25% lift must grade WIN")
        # +30.0% lift (20 -> 26) -> WIN
        self.assertEqual(_grade(26.0, 0)["verdict"], "WIN", "[F02] +30% lift must grade WIN")
        # +0% lift (20 -> 20) with >=1 verified conversion -> WIN
        self.assertEqual(_grade(20.0, 1)["verdict"], "WIN", "[F02] >=1 verified conversion at +0% lift must grade WIN")
        # +24.0% lift (20 -> 24.8, below +25% bar) with 0 conversions -> FLAT
        self.assertEqual(_grade(24.8, 0)["verdict"], "FLAT", "[F02] +24% lift (<25%) with 0 conversions must grade FLAT")
        # +10.0% lift (20 -> 22) with 0 conversions -> FLAT
        self.assertEqual(_grade(22.0, 0)["verdict"], "FLAT", "[F02] +10% lift with 0 conversions must grade FLAT")
        # 0 exposures -> KILL
        self.assertEqual(_grade(0.0, 0)["verdict"], "KILL", "[F02] 0 exposures at T+7 must grade KILL")
        # Negative regression (20 -> 14, -30%) with 0 conversions -> KILL
        self.assertEqual(_grade(14.0, 0)["verdict"], "KILL", "[F02] Negative lift regression with 0 conversions must grade KILL")

    # ------------------------------------------------------------------
    # Watchdog Escalation: Verified GREEN Baseline -> Real Breach Wakeup Proof
    # ------------------------------------------------------------------
    def test_watchdog_triggers_moss_wakeup_on_cro_concentration_stagnation_and_wow_drop(self) -> None:
        wd_mod = import_module_safe(WATCHDOG_SCRIPT, self, feature="F04")
        sc_mod = import_module_safe(SCORECARD_SCRIPT, self, feature="F01")
        sig = inspect.signature(wd_mod.evaluate_watchdog)
        scorecard_kw = next(
            (k for k in ("cro_coo_scorecard", "scorecard", "coo_scorecard") if k in sig.parameters),
            None,
        )
        self.assertIsNotNone(
            scorecard_kw,
            f"[F04] evaluate_watchdog() must accept a scorecard parameter (e.g. cro_coo_scorecard); params={list(sig.parameters)}",
        )
        assert scorecard_kw is not None

        # Step 1 (CRITICAL ANTI-VACUOUS BASELINE): Healthy inputs MUST produce GREEN & moss_wakeup_recommended=False!
        baseline = wd_mod.evaluate_watchdog(**make_healthy_watchdog_inputs())
        self.assertFalse(
            baseline.get("moss_wakeup_recommended"),
            f"[F04] Healthy watchdog baseline unexpectedly recommended wakeup (vacuous test guard): reasons={baseline.get('summary_reasons')}",
        )
        self.assertEqual(
            baseline.get("summary_reasons"),
            [],
            f"[F04] Healthy watchdog baseline must have empty summary_reasons, got {baseline.get('summary_reasons')}",
        )

        # Step 2: Real single-channel / video-only scorecard breach -> immediate wakeup (NOT CHAMBER_STALLED_48H!)
        vid_in = make_balanced_grade_a_scorecard_inputs()
        vid_commits = [{"sha": "v1", "subject": "feat(shorts): clip", "files": ["ecoback_shorts/a.py"], "repo": "agi-site"}]
        vid_in["commits_24h"] = vid_commits
        vid_in["commits_7d"] = vid_commits
        vid_sc = invoke_scorecard_evaluator(sc_mod, self, feature="F01", **vid_in)

        in_conc = make_healthy_watchdog_inputs()
        in_conc[scorecard_kw] = vid_sc
        out_conc = wd_mod.evaluate_watchdog(**in_conc)
        reasons_conc = " | ".join(out_conc.get("summary_reasons") or [])
        self.assertTrue(out_conc.get("moss_wakeup_recommended"), f"[F04] Watchdog failed to wake on single-channel/video-only scorecard: {out_conc}")
        self.assertNotIn("CHAMBER_STALLED_48H", reasons_conc)
        self.assertIn(
            "SINGLE_CHANNEL",
            reasons_conc,
            f"[F04] Watchdog single-channel wakeup must explicitly include SINGLE_CHANNEL reason, got: {reasons_conc}",
        )

        # Step 3: Real 14d stagnation scorecard breach -> immediate wakeup
        stag_in = make_balanced_grade_a_scorecard_inputs()
        stag_in["ga4_truth"] = {
            "fleet_diagnostics": {"fleet_wow_engaged_delta_pct": 5.0},
            "engines": {"E2_siteready_b2b": {"external_28d": {"engagedSessions": 2}, "wow_delta_pct": {"external_engaged_sessions": -5.0}}},
        }
        stag_in["stagnation_days_by_engine"] = {"E2_siteready_b2b": 14}
        stag_sc = invoke_scorecard_evaluator(sc_mod, self, feature="F01", **stag_in)

        in_stag = make_healthy_watchdog_inputs()
        in_stag[scorecard_kw] = stag_sc
        out_stag = wd_mod.evaluate_watchdog(**in_stag)
        reasons_stag = " | ".join(out_stag.get("summary_reasons") or [])
        self.assertTrue(out_stag.get("moss_wakeup_recommended"), f"[F04] Watchdog failed to wake on 14d stagnation scorecard: {out_stag}")
        self.assertNotIn("CHAMBER_STALLED_48H", reasons_stag)
        self.assertIn("STAGNATION", reasons_stag)

        # Step 4: Fleet GA4 WoW contraction <= -25% -> immediate wakeup
        in_wow = make_healthy_watchdog_inputs()
        in_wow["ga4_truth"] = {"fleet_diagnostics": {"fleet_wow_engaged_delta_pct": -32.0}}
        out_wow = wd_mod.evaluate_watchdog(**in_wow)
        reasons_wow = " | ".join(out_wow.get("summary_reasons") or [])
        self.assertTrue(out_wow.get("moss_wakeup_recommended"), f"[F04] Watchdog failed to wake on Fleet WoW <= -25%: {out_wow}")
        self.assertNotIn("CHAMBER_STALLED_48H", reasons_wow)
        self.assertRegex(reasons_wow, re.compile(r"WOW|25PCT|-32", re.I))


if __name__ == "__main__":
    unittest.main()
