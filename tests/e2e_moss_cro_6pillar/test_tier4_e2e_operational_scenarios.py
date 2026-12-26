"""Tier 4 Real-World End-to-End Operational Scenarios (All 6 Scenarios from SCOPE.md).

Scenario 1: Slow / Video-Only / Micro-UI CRO Week caught, capped, and escalated to MOSS wakeup automatically
Scenario 2: High-Velocity 10-Engine Weekly Ship-Loudly Launch (manifest -> 8 outputs -> ledger -> T+7 WIN -> Grade A)
Scenario 3: 14-Day Stagnation & Outbound Bounce Spike triggering auto-pivot + Resend circuit breaker pause
Scenario 4: Full Fleet Protocol Discovery Crawl (Dual A2A, SKILL.md, llms.txt, stdio MCPs, n8n, 6-host index sync)
Scenario 5: Full Constitutional & Governance Regression Fortress (constitution, 40/40 eval, 53+ ratchets, EcoBack, GA4)
Scenario 6: Full Cross-Engine Viral Artifact & Monetization Funnel Audit across E1-E5 + F0

Zero side effects on any live repository; all writes occur strictly inside tempfile.TemporaryDirectory().
"""
from __future__ import annotations

import datetime as dt
import inspect
import json
import re
import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path

_THIS_DIR = str(Path(__file__).resolve().parent)
if _THIS_DIR not in sys.path:
    sys.path.insert(0, _THIS_DIR)

from _helpers import (
    ACTIVE_6_HOSTS,
    AGI_SITE,
    AGISCORECARD_MCP,
    GETECOBACK_MCP,
    OPS_ENGINE_IDS,
    PINNED_ANALYTICS_HASH,
    SITEREADY_AI,
    SITEREADY_CLOUD,
    VERIFIED_AI_FREE_TIERS,
    check_cli_help_flags,
    compute_static_analytics_hash,
    extract_scorecard_caps,
    find_nested_key,
    find_nested_numeric,
    grade_at_most,
    import_module_safe,
    invoke_scorecard_evaluator,
    isolated_ledger_write_flags,
    make_balanced_grade_a_scorecard_inputs,
    make_famine_regimes,
    make_healthy_watchdog_inputs,
    parse_json_stdout,
    read_bpj_scripts_corpus,
    read_bpj_source_or_dist,
    read_json_required,
    read_text_required,
    require_file,
    resolve_nextjs_page_corpus,
    run_cmd,
    run_python_script,
    run_stdio_mcp_rpc,
    scan_no_secrets_or_pii,
    strip_html_scripts,
    strip_js_ts_comments,
    validate_dual_a2a_static,
    validate_feed_xml,
    validate_n8n_template,
    validate_skill_md,
)


class TestTier4E2EOperationalScenarios(unittest.TestCase):
    """6 full end-to-end real-world MOSS CRO/COO operational scenarios."""

    # ------------------------------------------------------------------
    # Scenario 1: Slow / Video-Only / Micro-UI CRO Week Caught, Capped & Escalated
    # ------------------------------------------------------------------
    def test_scenario_1_slow_video_only_micro_ui_cro_week_caught_capped_and_escalated(self) -> None:
        ic_mod = import_module_safe(AGI_SITE / "tools" / "fleet" / "opc_ic_audit_pack.py", self, feature="F04/S1")
        wd_mod = import_module_safe(AGI_SITE / "tools" / "fleet" / "opc_moss_watchdog.py", self, feature="F04/S1")
        require_file(AGI_SITE / "tools" / "fleet" / "opc_cro_coo_scorecard.py", self, feature="F01/S1")
        regimes = make_famine_regimes(("E2_siteready_b2b", "E3_thedollscout_us", "E4_buysomething_sourceradar"))

        # Day A: 0 commits in 24h -> Grade capped D (NEVER A!)
        zero_res = ic_mod.evaluate_cro_sre_cap_24h({"commits": []}, {"commits": []}, entity_famine_regimes=regimes)
        self.assertEqual(zero_res.get("recommended_grade_ceiling"), "D", f"[S1] 0-commit day must cap D: {zero_res}")

        # Day B: Micro-UI tweak on E2 + internal opc_ga4_truth edit -> capped <= C
        self.assertFalse(
            ic_mod.has_external_traffic_acquisition_signal(["tools/fleet/opc_ga4_truth.py"], "chore: update ga4 script", {"sre_quota_fix"}),
            "[S1] Internal opc_ga4_truth edit must NOT count as external acquisition",
        )
        micro_ui_res = ic_mod.evaluate_cro_sre_cap_24h(
            {
                "commits": [
                    {
                        "sha": "ui0001",
                        "subject": "style(siteready): tweak CTA padding",
                        "categories": ["ui_copy_change"],
                        "commit_class": "UI_COPY_COMMIT",
                        "entity_ids": ["E2_siteready_b2b"],
                        "has_external_acquisition": False,
                        "has_on_site_ui_only": True,
                    }
                ]
            },
            {"commits": []},
            entity_famine_regimes=regimes,
        )
        self.assertTrue(
            grade_at_most(str(micro_ui_res.get("recommended_grade_ceiling") or ""), "C"),
            f"[S1] Micro-UI day on famine engine must cap <= C: {micro_ui_res}",
        )

        # Day C: Video-only 24h (ENG_07 only) evaluated via real scorecard -> piped into IC -> capped <= C (strict AND!)
        sc_mod = import_module_safe(AGI_SITE / "tools" / "fleet" / "opc_cro_coo_scorecard.py", self, feature="F01/S1")
        vid_inputs = make_balanced_grade_a_scorecard_inputs()
        vid_commits = [
            {"sha": "vid001", "subject": "feat(shorts): ecoback short video clip", "files": ["ecoback_shorts/pipeline.py"], "repo": "agi-site"}
        ]
        vid_inputs["commits_24h"] = vid_commits
        vid_inputs["commits_7d"] = vid_commits
        vid_sc = invoke_scorecard_evaluator(sc_mod, self, feature="F01/S1", **vid_inputs)
        self.assertTrue(
            extract_scorecard_caps(vid_sc).get("video_tunnel_vision_violated_24h") is True,
            f"[S1] Real scorecard failed to flag video_tunnel_vision_violated_24h: {vid_sc.get('hard_caps')}",
        )
        self.assertTrue(grade_at_most(str(vid_sc.get("recommended_grade_ceiling") or ""), "C"))
        found_e7, e7_node = find_nested_key(vid_sc, "ENG_07_AI_VIDEO_SPOKE")
        self.assertTrue(found_e7)
        e7_pts = find_nested_numeric(e7_node, "pts_awarded", "score", "points") if isinstance(e7_node, dict) else find_nested_numeric(vid_sc, "eng07_video_pts_capped")
        self.assertIsNotNone(e7_pts)
        assert e7_pts is not None
        self.assertLessEqual(e7_pts, 2.0)

        ic_sig = inspect.signature(ic_mod.evaluate_cro_sre_cap_24h)
        ic_kwargs = {"entity_famine_regimes": regimes}
        if "cro_coo_scorecard" in ic_sig.parameters:
            ic_kwargs["cro_coo_scorecard"] = vid_sc
        vid_res = ic_mod.evaluate_cro_sre_cap_24h(
            {
                "commits": [
                    {
                        "sha": "vid001",
                        "subject": "feat(shorts): ecoback short video clip",
                        "categories": ["distribution_data_update"],
                        "commit_class": "FOUNDER_GROWTH_COMMIT",
                        "entity_ids": ["E1_getecoback_de_au"],
                        "has_external_acquisition": True,
                        "has_on_site_ui_only": False,
                    }
                ]
            },
            {"commits": []},
            **ic_kwargs,
        )
        self.assertTrue(
            bool(vid_res.get("video_tunnel_vision_violated_24h"))
            and grade_at_most(str(vid_res.get("recommended_grade_ceiling") or ""), "C"),
            f"[S1] Video-only 24h MUST set video_tunnel_vision_violated_24h=True AND cap IC ceiling <= C: {vid_res}",
        )

        # Watchdog: verify healthy baseline is GREEN/False FIRST, then escalate automatically on real vid_sc!
        sig = inspect.signature(wd_mod.evaluate_watchdog)
        sc_kw = next((k for k in ("cro_coo_scorecard", "scorecard", "coo_scorecard") if k in sig.parameters), None)
        self.assertIsNotNone(sc_kw, f"[S1] evaluate_watchdog must accept scorecard kwarg; params={list(sig.parameters)}")
        assert sc_kw is not None

        base_out = wd_mod.evaluate_watchdog(**make_healthy_watchdog_inputs())
        self.assertFalse(
            base_out.get("moss_wakeup_recommended"),
            f"[S1] Healthy watchdog baseline must NOT wake MOSS: {base_out.get('summary_reasons')}",
        )
        self.assertEqual(base_out.get("summary_reasons"), [])

        wd_inputs = make_healthy_watchdog_inputs()
        wd_inputs["ic_audit"]["git_forensics"]["cro_sre_cap_24h"] = micro_ui_res
        wd_inputs[sc_kw] = vid_sc
        wd_out = wd_mod.evaluate_watchdog(**wd_inputs)
        reasons_str = " | ".join(wd_out.get("summary_reasons") or [])
        self.assertTrue(
            wd_out.get("moss_wakeup_recommended"),
            f"[S1] Watchdog failed to wake MOSS on Slow/Video-Only/Micro-UI CRO week: {wd_out}",
        )
        self.assertNotIn("CHAMBER_STALLED_48H", reasons_str)
        self.assertRegex(reasons_str, re.compile(r"SINGLE_CHANNEL|CRO_KPI_MISS|CRO_SRE", re.I))

    # ------------------------------------------------------------------
    # Scenario 2: High-Velocity 10-Engine Weekly Ship-Loudly Launch
    # ------------------------------------------------------------------
    def test_scenario_2_high_velocity_10_engine_weekly_ship_loudly_launch(self) -> None:
        atomizer = AGI_SITE / "tools" / "fleet" / "opc_content_atomizer.py"
        ledger = AGI_SITE / "tools" / "fleet" / "opc_experiment_ledger.py"
        scorecard = AGI_SITE / "tools" / "fleet" / "opc_cro_coo_scorecard.py"
        require_file(atomizer, self, feature="F03/S2")
        require_file(ledger, self, feature="F02/S2")
        require_file(scorecard, self, feature="F01/S2")

        with tempfile.TemporaryDirectory() as tmp:
            tmp_dir = Path(tmp)
            # Step 1: Compile 1 flagship weekly manifest into 8 synchronized native outputs
            manifest = {
                "launch_id": "s2-ship-loudly-2026-w52-profound-rescue",
                "campaign_id": "s2-ship-loudly-2026-w52-profound-rescue",
                "engine_site": "E2_siteready_b2b",
                "ops_engine_id": "ENG_08_COMPETITOR_VACUUM",
                "title": "Self-Serve AI Search & EU Battery DPP Rescue (Post-Profound Starter Retirement)",
                "summary": "Live n=273 benchmark + zero-auth A2A/GET oracle + $9.90-$499 self-serve ladder + CC-BY-4.0 dataset.",
                "canonical_url": "https://siteready.agiscorecard.com/vs/profound",
                "target_url": "https://siteready.agiscorecard.com/vs/profound",
                "host": "siteready.agiscorecard.com",
                "dataset_url": "https://github.com/f-tiger/siteready-ai/tree/main/benchmarks",
                "license": "CC-BY-4.0",
                "published_utc": "2026-12-14T12:00:00Z",
                "key_findings": [
                    "Profound retired self-serve Starter/Growth in Sept 2026",
                    "SiteReady ships $9.90/$29/$79/$99/$499 self-serve with n=273 open benchmark",
                ],
                "metrics": [
                    {"label": "Benchmarked Sites", "value": 273, "unit": "sites"},
                    {"label": "Entry Tier", "value": 9.9, "unit": "USD"},
                ],
                "go_short_code": "19",
                "go_url": "https://getecoback.com/go.html#19",
            }
            m_path = tmp_dir / "manifest.json"
            out_dir = tmp_dir / "pack"
            m_path.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
            run_python_script(atomizer, ["--manifest", str(m_path), "--out-dir", str(out_dir)], tc=self, feature="S2")

            pack_root = out_dir if (out_dir / "01-web-indexnow.json").is_file() else out_dir / manifest["launch_id"]
            expected_files = (
                "01-web-indexnow.json",
                "02-dataset-release.md",
                "03-agent-protocol-llms-a2a.md",
                "04-x-thread-and-card.svg",
                "05-video-short-hook.json",
                "06-atom-rss-digest.xml",
                "07-viral-embed-badge-n8n.json",
                "08-community-combat-brief-readonly.md",
            )
            for fname in expected_files:
                fpath = require_file(pack_root / fname, self, feature="S2")
                scan_no_secrets_or_pii(fpath.read_text(encoding="utf-8"), self, feature="S2", context=fname)

            # Validate SVG, XML, JSON, and read-only guard
            ET.fromstring((pack_root / "04-x-thread-and-card.svg").read_text(encoding="utf-8").strip())
            validate_feed_xml(
                (pack_root / "06-atom-rss-digest.xml").read_text(encoding="utf-8"),
                self,
                expected_host="siteready.agiscorecard.com",
                feature="S2",
            )
            brief = (pack_root / "08-community-combat-brief-readonly.md").read_text(encoding="utf-8")
            self.assertRegex(brief, re.compile(r"auto_post_allowed\s*[:=]\s*false", re.I))

            # Step 2: Register Launch #1 in isolated temp ledger & verify T+7 WIN grading
            help_txt = check_cli_help_flags(ledger)
            exp_payload = {
                "campaign_id": manifest["campaign_id"],
                "engine_site": "E2_siteready_b2b",
                "ops_engine_id": "ENG_08_COMPETITOR_VACUUM",
                "channel_pillar": "ship_loudly_atomizer",
                "shipped_utc": "2026-12-14T12:00:00Z",
                "target_url_or_asset": "https://siteready.agiscorecard.com/vs/profound",
                "baseline_t0": {
                    "external_engaged_7d": 20.0,
                    "verified_conversions_7d": 0.0,
                    "verified_ide_calls_7d": 0.0,
                    "badge_verified_7d": 0.0,
                    "paid_orders_7d": 0.0,
                },
            }
            exp_path = tmp_dir / "exp.json"
            exp_path.write_text(json.dumps(exp_payload, indent=2), encoding="utf-8")
            iso = isolated_ledger_write_flags(help_txt, tmp_dir)
            self.assertIsNotNone(iso, "[S2] opc_experiment_ledger.py must expose isolated output flags")
            assert iso is not None
            extra_args, temp_ledger = iso
            run_python_script(ledger, ["--register", str(exp_path), "--write", *extra_args], tc=self, feature="S2")
            run_python_script(ledger, ["--grade-due", "--write", *extra_args], tc=self, feature="S2")
            require_file(temp_ledger, self, feature="S2", desc="isolated temp ledger")
            self.assertIn(manifest["campaign_id"], temp_ledger.read_text(encoding="utf-8"))

            # Grade Launch #1 against real +60% human lift & 2 verified Creem orders -> MUST verdict WIN!
            led_mod = import_module_safe(ledger, self, feature="F02/S2")
            now_dt = dt.datetime(2026, 12, 22, 12, 0, 0, tzinfo=dt.timezone.utc)
            win_telemetry = {
                "ga4_truth": {"engines": {"E2_siteready_b2b": {"external_7d": {"engagedSessions": 32, "activeUsers": 30}}}},
                "cmo": {"creem": {"summary": {"byPartition": {"siteready_core": {"paidOrders": 2}}}}},
            }
            graded_records = led_mod.grade_due_experiments([exp_payload], win_telemetry, now_utc=now_dt)
            self.assertEqual(
                graded_records[0]["verdict"],
                "WIN",
                f"[S2] Launch #1 with +60% human lift + 2 paid orders MUST grade WIN: {graded_records[0]}",
            )
            self.assertEqual(graded_records[0]["recommended_action"], "SCALE")

        # Step 3: Pipe graded WIN Launch #1 + balanced 10-engine week into real scorecard -> MUST achieve Grade A!
        sc_mod = import_module_safe(scorecard, self, feature="F01/S2")
        bal_in = make_balanced_grade_a_scorecard_inputs(now=now_dt)
        bal_in["experiment_records"] = graded_records
        bal_in["atomized_packs_7d"] = 1
        sc_doc = invoke_scorecard_evaluator(sc_mod, self, feature="F01/S2", **bal_in)
        self.assertIn(
            str(sc_doc.get("final_grade") or ""),
            ("A-", "A", "A+"),
            f"[S2] Balanced 10-engine week with Launch #1 WIN MUST earn Grade A, got {sc_doc.get('final_grade')!r} (caps={sc_doc.get('active_caps')})",
        )
        self.assertIn(
            sc_doc.get("recommended_grade_ceiling"),
            ("A", "A+"),
            f"[S2] Balanced 10-engine week must have uncapped ceiling 'A'/'A+', got {sc_doc.get('recommended_grade_ceiling')!r}",
        )
        self.assertFalse(any(extract_scorecard_caps(sc_doc).values()), f"[S2] Unexpected cap tripped: {sc_doc.get('hard_caps')}")
        for eid in OPS_ENGINE_IDS:
            self.assertIn(eid, json.dumps(sc_doc))

    # ------------------------------------------------------------------
    # Scenario 3: 14-Day Stagnation & Outbound Bounce Spike -> Pivot + Breaker Pause
    # ------------------------------------------------------------------
    def test_scenario_3_14d_stagnation_and_outbound_bounce_spike_triggers_pivot_and_pause(self) -> None:
        # 1. SiteReady outbound circuit breaker tightened to <=2.0% bounce / <=0.1% complaint in BOTH files
        ctrl_src = strip_js_ts_comments(
            read_text_required(
                SITEREADY_CLOUD / "apps" / "web" / "src" / "lib" / "gtm" / "autonomy-controller.ts",
                self,
                feature="F09/S3",
            )
        )
        disp_src = strip_js_ts_comments(
            read_text_required(
                SITEREADY_CLOUD / "tools" / "gtm" / "auto-dispatcher.mjs",
                self,
                feature="F09/S3",
            )
        )
        m_b = re.search(r"DEFAULT_GTM_BOUNCE_BREAKER_PCT\s*=\s*([0-9.]+)", ctrl_src)
        m_c = re.search(r"COMPLAINT_BREAKER_RATE_14D\s*=\s*([0-9.]+)", ctrl_src)
        self.assertTrue(m_b and float(m_b.group(1)) <= 2.0, "[S3] autonomy-controller.ts bounce breaker must be <= 2.0%")
        self.assertTrue(m_c and float(m_c.group(1)) <= 0.001, "[S3] autonomy-controller.ts complaint breaker must be <= 0.1% (0.001)")
        m_db = re.search(r"(?:DEFAULT_)?(?:HARD_)?BOUNCE_BREAKER_PCT\s*=\s*([0-9.]+)", disp_src)
        m_dc = re.search(r"(?:DEFAULT_)?COMPLAINT_BREAKER_RATE_14D\s*=\s*([0-9.]+)", disp_src)
        self.assertTrue(m_db and float(m_db.group(1)) <= 2.0, "[S3] auto-dispatcher.mjs bounce breaker must be <= 2.0%")
        self.assertTrue(m_dc and float(m_dc.group(1)) <= 0.001, "[S3] auto-dispatcher.mjs complaint breaker must be <= 0.1% (0.001)")

        # 2. Primary domain sender rejection verified live via offline dry-run
        bad_sender = run_cmd(
            ["node", "tools/gtm/auto-dispatcher.mjs", "--dry-run"],
            cwd=SITEREADY_CLOUD,
            env_overrides={"OUTREACH_FROM_EMAIL": "growth@agiscorecard.com"},
            timeout=20,
        )
        self.assertNotEqual(bad_sender.returncode, 0, "[S3] Failed to block agiscorecard.com sender")
        self.assertIn("FORBIDDEN_SENDER_DOMAIN", bad_sender.stdout + "\n" + bad_sender.stderr)

        # 3. Execute REAL scorecard evaluator on 14d stagnation + 2.5% bounce spike
        sc_mod = import_module_safe(AGI_SITE / "tools" / "fleet" / "opc_cro_coo_scorecard.py", self, feature="F01/S3")
        stag_in = make_balanced_grade_a_scorecard_inputs()
        stag_in["ga4_truth"] = {
            "fleet_diagnostics": {"fleet_wow_engaged_delta_pct": -12.0},
            "engines": {
                "E2_siteready_b2b": {
                    "external_28d": {"engagedSessions": 4},
                    "commercial_events_28d": {"sr_audit_viewed": 4},
                    "wow_delta_pct": {"external_engaged_sessions": -10.0},
                }
            },
        }
        stag_in["stagnation_days_by_engine"] = {"E2_siteready_b2b": 14}
        stag_in["hard_bounce_pct_override"] = 2.5
        stag_sc = invoke_scorecard_evaluator(sc_mod, self, feature="F01/S3", **stag_in)
        stag_caps = extract_scorecard_caps(stag_sc)
        self.assertTrue(stag_caps.get("stagnation_auto_pivot_triggered") is True, f"[S3] Missing stagnation trigger: {stag_caps}")
        self.assertTrue(stag_caps.get("reputation_anti_slop_breaker_tripped") is True, f"[S3] Missing reputation breaker: {stag_caps}")
        self.assertTrue(stag_sc.get("outbound_auto_paused") is True, "[S3] Bounce spike MUST auto-pause outbound")
        self.assertTrue(grade_at_most(str(stag_sc.get("final_grade") or ""), "C"), f"[S3] Expected final_grade <= C, got {stag_sc.get('final_grade')!r}")

        # 4. Watchdog: verify healthy baseline is GREEN/False FIRST, then pipe real stag_sc -> MOSS wakeup!
        wd_mod = import_module_safe(AGI_SITE / "tools" / "fleet" / "opc_moss_watchdog.py", self, feature="F04/S3")
        sig = inspect.signature(wd_mod.evaluate_watchdog)
        sc_kw = next((k for k in ("cro_coo_scorecard", "scorecard", "coo_scorecard") if k in sig.parameters), None)
        self.assertIsNotNone(sc_kw, "[S3] evaluate_watchdog must wire scorecard escalation")
        assert sc_kw is not None

        base_out = wd_mod.evaluate_watchdog(**make_healthy_watchdog_inputs())
        self.assertFalse(base_out.get("moss_wakeup_recommended"), f"[S3] Healthy watchdog baseline must be False: {base_out.get('summary_reasons')}")
        self.assertEqual(base_out.get("summary_reasons"), [])

        wd_inputs = make_healthy_watchdog_inputs()
        wd_inputs[sc_kw] = stag_sc
        wd_out = wd_mod.evaluate_watchdog(**wd_inputs)
        reasons_str = " | ".join(wd_out.get("summary_reasons") or [])
        self.assertTrue(wd_out.get("moss_wakeup_recommended"), f"[S3] Watchdog must wake MOSS on stagnation + bounce spike: {wd_out}")
        self.assertNotIn("CHAMBER_STALLED_48H", reasons_str)
        self.assertIn("STAGNATION", reasons_str)

    # ------------------------------------------------------------------
    # Scenario 4: Full Fleet Protocol Discovery Crawl (AI Agent Perspective)
    # ------------------------------------------------------------------
    def test_scenario_4_full_fleet_protocol_discovery_crawl_as_ai_agent(self) -> None:
        # 1. Dual A2A cards across ALL 6 active hosts
        for host, wk_dir, forbid_aff in (
            ("getecoback.com", AGI_SITE / "sites" / "getecoback" / "site" / ".well-known", True),
            ("thedollscout.com", AGI_SITE / "sites" / "thedollscout" / ".well-known", False),
            ("source.agiscorecard.com", AGI_SITE / "sites" / "buysomething" / "site" / ".well-known", False),
            ("agiscorecard.com", AGI_SITE / "sites" / "agiscorecard" / ".well-known", False),
        ):
            validate_dual_a2a_static(
                wk_dir / "agent-card.json",
                wk_dir / "agent.json",
                self,
                expected_host=host,
                feature="S4-A2A",
                forbid_affiliate=forbid_aff,
            )
        # SiteReady A2A routes exist
        sr_wk = SITEREADY_CLOUD / "apps" / "web" / "src" / "app" / ".well-known"
        require_file(sr_wk / "agent-card.json" / "route.ts", self, feature="S4-A2A")
        require_file(sr_wk / "agent.json" / "route.ts", self, feature="S4-A2A")
        # BaiPiaoJi A2A exists in source/dist or build.mjs
        bpj_c, _ = read_bpj_source_or_dist(".well-known/agent-card.json")
        bpj_a, _ = read_bpj_source_or_dist(".well-known/agent.json")
        if bpj_c and bpj_a:
            validate_dual_a2a_static(bpj_c, bpj_a, self, expected_host="baipiaoji.com", feature="S4-A2A")
        else:
            corpus = read_bpj_scripts_corpus(strip_comments=True)
            self.assertTrue("agent-card.json" in corpus and "agent.json" in corpus, "[S4] BaiPiaoJi missing Dual A2A")

        # 2. All SKILL.md packs parse cleanly
        for skill_p, forbid_aff in (
            (SITEREADY_AI / "skills" / "eu-battery-dpp-2027" / "SKILL.md", False),
            (SITEREADY_AI / "skills" / "siteready-audit" / "SKILL.md", False),
            (AGI_SITE / "sites" / "getecoback" / "site" / "SKILL.md", True),
            (AGI_SITE / "sites" / "thedollscout" / "SKILL.md", False),
            (AGI_SITE / "sites" / "buysomething" / "site" / "SKILL.md", False),
            (AGI_SITE / "sites" / "agiscorecard" / "SKILL.md", False),
            (AGISCORECARD_MCP / "skills" / "agi-scorecard" / "SKILL.md", False),
            (GETECOBACK_MCP / "skills" / "ecoback-raumklima" / "SKILL.md", True),
            (VERIFIED_AI_FREE_TIERS / "skills" / "ai-free-tiers" / "SKILL.md", False),
        ):
            validate_skill_md(skill_p, self, feature="S4-SKILL", forbid_affiliate=forbid_aff)

        # 3. Live offline stdio JSON-RPC crawl on all 3 zero-dep companion MCPs
        agi_rpc = run_stdio_mcp_rpc(
            ["node", "mcp-stdio.mjs"],
            [{"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {"protocolVersion": "2025-06-18", "capabilities": {}, "clientInfo": {"name": "agent", "version": "1"}}}],
            cwd=AGISCORECARD_MCP,
            tc=self,
            feature="S4-MCP",
        )
        self.assertEqual((((agi_rpc[1].get("result") or {}).get("serverInfo") or {}).get("version")), "1.2.0")

        eco_rpc = run_stdio_mcp_rpc(
            ["node", "src/server.mjs", "--curated"],
            [
                {"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {"protocolVersion": "2025-06-18", "capabilities": {}, "clientInfo": {"name": "agent", "version": "1"}}},
                {"jsonrpc": "2.0", "id": 2, "method": "tools/call", "params": {"name": "fenster_oberflaeche_taucheck", "arguments": {"room_c": 20, "room_rh_pct": 60, "surface_c": 10}}},
            ],
            cwd=GETECOBACK_MCP,
            tc=self,
            feature="S4-MCP",
        )
        self.assertIn("https://getecoback.com/", str((((eco_rpc[2].get("result") or {}).get("structuredContent") or {}).get("interactive_url") or "")))
        self.assertNotIn("amazon.", json.dumps(eco_rpc).lower())

        bpj_rpc = run_stdio_mcp_rpc(
            ["node", "mcp-stdio.mjs"],
            [
                {"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {"protocolVersion": "2025-06-18", "capabilities": {}, "clientInfo": {"name": "agent", "version": "1"}}},
                {"jsonrpc": "2.0", "id": 2, "method": "tools/call", "params": {"name": "get_free_tier_limit", "arguments": {"slug": "deepseek"}}},
            ],
            cwd=VERIFIED_AI_FREE_TIERS,
            tc=self,
            feature="S4-MCP",
        )
        self.assertFalse((bpj_rpc[2].get("result") or {}).get("isError"))

        # 4. Every n8n template across all repos validates cleanly (>=7 templates)
        templates: list[Path] = []
        for root in (
            SITEREADY_AI / "templates" / "n8n",
            AGISCORECARD_MCP / "templates" / "n8n",
            GETECOBACK_MCP / "templates" / "n8n",
            VERIFIED_AI_FREE_TIERS / "templates" / "n8n",
            AGI_SITE / "sites" / "buysomething",
            AGI_SITE / "sites" / "thedollscout",
            AGI_SITE / "datasets",
        ):
            if root.is_dir():
                templates.extend(p for p in root.rglob("*.json") if "n8n" in str(p).lower())
        templates = sorted(set(templates))
        self.assertGreaterEqual(len(templates), 7, f"[S4] Expected >=7 fleet n8n templates, found {len(templates)}")
        for t in templates:
            validate_n8n_template(t, self, feature="S4-n8n")

        # 5. 6-host fleet index sync dry-run covers exact 6 active hosts
        idx_proc = run_cmd(
            ["node", "tools/seo/post-deploy-fleet-index-sync.mjs", "--dry-run"],
            cwd=SITEREADY_CLOUD,
            timeout=20,
        )
        self.assertEqual(idx_proc.returncode, 0)
        idx_doc = parse_json_stdout(idx_proc, self, feature="S4", context="6-host index sync")
        self.assertEqual({d["host"] for d in (idx_doc.get("domains") or [])}, set(ACTIVE_6_HOSTS))

    # ------------------------------------------------------------------
    # Scenario 5: Full Constitutional & Governance Regression Fortress
    # ------------------------------------------------------------------
    def test_scenario_5_full_constitutional_and_governance_regression_fortress(self) -> None:
        # 1. Immutable constitution + charter + diff verification
        run_python_script(AGI_SITE / "tools" / "fleet" / "opc_moss_constitution.py", ["--selftest"], tc=self, feature="S5")
        vc_proc = run_python_script(
            AGI_SITE / "tools" / "fleet" / "opc_moss_constitution.py",
            ["--validate-charter", "data/opc-moss-charter.json"],
            tc=self,
            feature="S5",
        )
        self.assertTrue(parse_json_stdout(vc_proc, self, feature="S5", context="validate-charter").get("valid"))
        vd_proc = run_python_script(
            AGI_SITE / "tools" / "fleet" / "opc_moss_constitution.py",
            ["--verify-diff", "origin/main", "--strict-moss-branch"],
            tc=self,
            feature="S5",
        )
        self.assertTrue(parse_json_stdout(vd_proc, self, feature="S5", context="verify-diff").get("ok"))

        # 2. 40/40 opc-eval CI + Casebook + RSI 53+ ratchets + Furnace offline gates
        ci_proc = run_python_script(AGI_SITE / "tools" / "fleet" / "opc_eval_runner.py", ["--mode", "ci"], tc=self, feature="S5")
        ci = parse_json_stdout(ci_proc, self, feature="S5", context="opc_eval_runner --mode ci")
        self.assertTrue(ci.get("ok") and ci.get("passed_tasks") == 40)
        run_python_script(AGI_SITE / "tools" / "fleet" / "opc_casebook.py", ["--selftest"], tc=self, feature="S5")

        rsi_proc = run_python_script(AGI_SITE / "tools" / "fleet" / "opc_rsi_evolution.py", ["--stress-test-rsi"], tc=self, feature="S5")
        rsi_res = parse_json_stdout(rsi_proc, self, feature="S5", context="--stress-test-rsi")
        self.assertTrue(rsi_res.get("stress_test_ok"))
        ratchet_doc = read_json_required(AGI_SITE / "data" / "rsi-company" / "rsi-eval-ratchet.json", self, feature="S5")
        self.assertGreaterEqual(len(ratchet_doc.get("rules") or ratchet_doc.get("ratchets") or []), 53)

        run_python_script(AGI_SITE / "tools" / "fleet" / "opc_furnace_v3_gates.py", ["--selftest", "--offline"], tc=self, feature="S5")

        # 3. Core governance selftests
        for script_name in (
            "opc_cro_coo_scorecard.py",
            "opc_experiment_ledger.py",
            "opc_content_atomizer.py",
            "opc_ic_audit_pack.py",
            "opc_moss_watchdog.py",
            "opc_cro_ops_audit.py",
            "opc_git_ship.py",
        ):
            run_python_script(AGI_SITE / "tools" / "fleet" / script_name, ["--selftest"], tc=self, feature="S5")

        # 4. EcoBack full verifier fortress + Analytics hash & coverage
        run_python_script(AGI_SITE / "tools" / "verify_getecoback.py", [], tc=self, feature="S5", timeout=45)
        run_python_script(AGI_SITE / "sites" / "getecoback" / "tools" / "check_events.py", [], tc=self, feature="S5")
        run_python_script(AGI_SITE / "sites" / "getecoback" / "tools" / "check_storage_veto.py", [], tc=self, feature="S5")

        self.assertEqual(compute_static_analytics_hash(), PINNED_ANALYTICS_HASH)
        run_python_script(AGI_SITE / "tools" / "fleet-analytics" / "test_coverage.py", [], tc=self, feature="S5")
        for site_key in ("agi", "eco", "siteready"):
            run_python_script(AGI_SITE / "tools" / "fleet-analytics" / "coverage.py", ["--site", site_key], tc=self, feature="S5")

    # ------------------------------------------------------------------
    # Scenario 6: Full Cross-Engine Viral Artifact & Monetization Funnel Audit (E1-E5 + F0)
    # ------------------------------------------------------------------
    def test_scenario_6_full_cross_engine_viral_artifact_and_monetization_funnel_audit(self) -> None:
        # E1 GetEcoBack: leaderboard + 7-widget iframe embed + fenster zero-Amazon intact
        require_file(AGI_SITE / "sites" / "getecoback" / "site" / "leaderboard" / "tco-entfeuchter-2026.html", self, feature="S6-E1")
        e1_bs = read_text_required(AGI_SITE / "sites" / "getecoback" / "tools" / "build_structure.py", self, feature="S6-E1")
        self.assertIn("widgets/taupunkt.html", e1_bs)
        self.assertRegex(e1_bs, re.compile(r"iframe|einbetten|embed", re.I))
        fenster = read_text_required(AGI_SITE / "sites" / "getecoback" / "site" / "guide" / "fenster-beschlagen-aussen.html", self, feature="S6-E1")
        for raw_bad in ("amazon.de", "amazon.com", "amzn.to", "tag=getecoback"):
            self.assertNotIn(raw_bad, fenster.lower())
        self.assertIsNone(re.search(r"tag=getecoback|data-affiliate", strip_html_scripts(fenster), re.I))

        # E2 SiteReady: /vs/profound + /benchmarks badge drawer (resolving modular components!) + (dpp) zero-cookie
        sr_web_src = SITEREADY_CLOUD / "apps" / "web" / "src"
        sr_mkt = sr_web_src / "app" / "(marketing)"
        profound = read_text_required(sr_mkt / "vs" / "profound" / "page.tsx", self, feature="S6-E2")
        self.assertTrue("$9.90" in profound and "$499" in profound)
        bench_corpus = resolve_nextjs_page_corpus(sr_mkt / "benchmarks" / "page.tsx", sr_web_src)
        self.assertIn("/api/scorecard/badge/", bench_corpus)
        dpp_layout = strip_js_ts_comments(
            read_text_required(sr_web_src / "app" / "(dpp)" / "layout.tsx", self, feature="S6-E2")
        )
        self.assertNotIn("FleetGa4Bridge", dpp_layout)
        self.assertNotIn("gtag", dpp_layout)

        # E3 TheDollScout: pull-odds leaderboard + shareable wish-card + above-fold US /dp/
        require_file(AGI_SITE / "sites" / "thedollscout" / "leaderboard" / "pull-odds.html", self, feature="S6-E3")
        require_file(AGI_SITE / "datasets" / "blind-box-pull-rates" / "datapackage.json", self, feature="S6-E3")
        smiski = read_text_required(AGI_SITE / "sites" / "thedollscout" / "brands" / "smiski.html", self, feature="S6-E3")
        body_pos = max(0, smiski.lower().find("<body"))
        self.assertRegex(smiski[body_pos : body_pos + 9000], re.compile(r"amazon\.com/dp/[A-Z0-9]{10}[^\"]*tag=ecoback0d-20", re.I))

        # E4 BuySomething / SourceRadar: tariff-shock-index + above-fold $29/$39 Creem + embed + fixed growth pack
        require_file(AGI_SITE / "sites" / "buysomething" / "site" / "tariff-shock-index.html", self, feature="S6-E4")
        e4_idx = read_text_required(AGI_SITE / "sites" / "buysomething" / "site" / "index.html", self, feature="S6-E4")
        self.assertTrue("/api/creem/checkout?sku=pack" in e4_idx and "/api/creem/checkout?sku=tradetwin" in e4_idx)
        self.assertIn("/embed/tradetwin-widget.js", e4_idx)
        e4_pack = read_text_required(AGI_SITE / "sites" / "buysomething" / "tools" / "gen_tradetwin_growth_pack.py", self, feature="S6-E4")
        self.assertTrue("$29" in e4_pack and "$39" in e4_pack)

        # E5 BaiPiaoJi: shrinkflation leaderboard + opt-in Resend subs (zero submissions) + live verify-badge UI
        bpj_lb_p, bpj_lb_raw = read_bpj_source_or_dist("leaderboard/shrinkflation.html")
        bpj_corpus = read_bpj_scripts_corpus(strip_comments=True)
        self.assertTrue(bpj_lb_raw is not None or "leaderboard/shrinkflation.html" in bpj_corpus, "[S6-E5] Missing shrinkflation leaderboard")
        self.assertIn("/api/verify-badge", bpj_corpus)
        bpj_disp = strip_js_ts_comments(
            read_text_required(AGI_SITE / "sites" / "baipiaoji" / "functions" / "api" / "dispatch-changes.js", self, feature="S6-E5")
        )
        self.assertIn("RESEND_API_KEY", bpj_disp)
        self.assertIsNone(re.search(r"\b(?:FROM|JOIN)\s+submissions\b", bpj_disp, re.I))

        # F0 AGIScorecard: all 19 articles bridged (including cn.html) + badges + backlinks
        run_python_script(
            AGI_SITE / "sites" / "agiscorecard" / "tools" / "build_article_bofu_bridges.py",
            ["--check"],
            tc=self,
            feature="S6-F0",
        )
        self.assertIn('data-agi-bofu-bridge="1"', read_text_required(AGI_SITE / "sites" / "agiscorecard" / "cn.html", self, feature="S6-F0"))
        run_python_script(AGI_SITE / "tools" / "fleet" / "backlinks.py", ["--selftest"], tc=self, feature="S6-F0")


if __name__ == "__main__":
    unittest.main()
