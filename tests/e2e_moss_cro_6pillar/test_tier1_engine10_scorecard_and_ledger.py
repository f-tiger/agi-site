"""Tier 1 Feature Coverage — Engine 10: Anti-Goodhart CRO/COO Scorecard (F01) & Experiment Ledger (F02).

Pure stdlib opaque-box tests against PROJECT.md Interface Contracts #1 & #2.
Strictly read-only against live repo data; registration/grading writes occur ONLY in TemporaryDirectory.
"""
from __future__ import annotations

import datetime as dt
import json
import sys
import tempfile
import unittest
from pathlib import Path
from typing import Any

_THIS_DIR = str(Path(__file__).resolve().parent)
if _THIS_DIR not in sys.path:
    sys.path.insert(0, _THIS_DIR)

from _helpers import (
    AGI_SITE,
    OPS_ENGINE_IDS,
    check_cli_help_flags,
    extract_scorecard_caps,
    find_nested_key,
    find_nested_numeric,
    import_module_safe,
    invoke_scorecard_evaluator,
    isolated_ledger_write_flags,
    make_balanced_grade_a_scorecard_inputs,
    parse_json_stdout,
    read_json_required,
    read_text_required,
    require_file,
    run_python_script,
    scan_no_secrets_or_pii,
)

SCORECARD_SCRIPT = AGI_SITE / "tools" / "fleet" / "opc_cro_coo_scorecard.py"
SCORECARD_JSON = AGI_SITE / "data" / "opc-cro-coo-scorecard.json"
SCORECARD_MD = AGI_SITE / "docs" / "opc-cro-coo-scorecard.md"

LEDGER_SCRIPT = AGI_SITE / "tools" / "fleet" / "opc_experiment_ledger.py"
LEDGER_JSONL = AGI_SITE / "data" / "opc-experiment-ledger.jsonl"
LEDGER_MD = AGI_SITE / "docs" / "opc-experiment-ledger.md"
BET_OUTCOMES_JSONL = AGI_SITE / "data" / "opc-eval" / "results" / "bet-outcomes.jsonl"


class TestTier1Engine10ScorecardAndLedger(unittest.TestCase):
    """Isolated happy-path coverage for F01 (Scorecard) and F02 (Experiment Ledger)."""

    # ------------------------------------------------------------------
    # F01 — Anti-Goodhart Multiplicative CRO/COO KPI Scorecard
    # ------------------------------------------------------------------
    def test_f01_scorecard_cli_selftest_passes(self) -> None:
        proc = run_python_script(SCORECARD_SCRIPT, ["--selftest"], tc=self, feature="F01")
        combined = (proc.stdout + "\n" + proc.stderr).lower()
        self.assertTrue(
            "ok" in combined or "pass" in combined,
            f"[F01] --selftest exited 0 without confirmation output: {combined[:400]}",
        )

    def test_f01_ops_engine_ids_registers_exact_10_ai_native_engines(self) -> None:
        mod = import_module_safe(SCORECARD_SCRIPT, self, feature="F01")
        exported = getattr(mod, "OPS_ENGINE_IDS", None)
        self.assertIsNotNone(exported, "[F01] opc_cro_coo_scorecard.py must export OPS_ENGINE_IDS")
        self.assertEqual(
            tuple(exported),
            OPS_ENGINE_IDS,
            f"[F01] OPS_ENGINE_IDS must match exact 10-engine registry from PROJECT.md: {OPS_ENGINE_IDS}",
        )

    def test_f01_scorecard_json_cli_emits_multiplicative_schema_without_writing(self) -> None:
        before_json = SCORECARD_JSON.read_bytes() if SCORECARD_JSON.is_file() else None
        before_md = SCORECARD_MD.read_bytes() if SCORECARD_MD.is_file() else None

        proc = run_python_script(SCORECARD_SCRIPT, ["--json"], tc=self, feature="F01")
        doc = parse_json_stdout(proc, self, feature="F01", context="opc_cro_coo_scorecard --json")
        self.assertIsInstance(doc, dict, "[F01] --json stdout must be a JSON object")

        # Verify read-only behavior (no repo mutation without --write)
        after_json = SCORECARD_JSON.read_bytes() if SCORECARD_JSON.is_file() else None
        after_md = SCORECARD_MD.read_bytes() if SCORECARD_MD.is_file() else None
        self.assertEqual(before_json, after_json, "[F01] --json without --write must not mutate data/opc-cro-coo-scorecard.json")
        self.assertEqual(before_md, after_md, "[F01] --json without --write must not mutate docs/opc-cro-coo-scorecard.md")

        # Verify multiplicative score formula fields from PROJECT.md Interface Contract #1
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
            self.assertIsNotNone(val, f"[F01] Scorecard JSON missing numeric field '{label}'. Keys: {sorted(doc.keys())}")

        assert base_score is not None and m_div is not None and m_rep is not None and m_exp is not None and final_score is not None
        self.assertGreaterEqual(base_score, 0.0)
        self.assertLessEqual(base_score, 100.0)
        expected_final = round(base_score * m_div * m_rep * m_exp, 1)
        self.assertAlmostEqual(
            final_score,
            expected_final,
            delta=0.15,
            msg=f"[F01] final_kpi_score ({final_score}) != round(base_score*m_div*m_rep*m_exp, 1) ({expected_final})",
        )

        # Verify all 10 engines and all 5 hard cap flags are surfaced in JSON output
        blob = json.dumps(doc, ensure_ascii=False)
        for eng_id in OPS_ENGINE_IDS:
            self.assertIn(eng_id, blob, f"[F01] Scorecard JSON missing ops engine '{eng_id}'")
        for cap_key in (
            "zero_ops_output_24h",
            "zero_micro_ui_cap_violated_24h",
            "single_channel_concentration_violated_7d",
            "video_tunnel_vision_violated_24h",
            "stagnation_auto_pivot_triggered",
            "reputation_anti_slop_breaker_tripped",
            "weekly_ship_loudly_missed_7d",
        ):
            self.assertIn(cap_key, blob, f"[F01] Scorecard JSON missing hard-cap flag '{cap_key}'")

        # Verify ENG_07 video spoke cap <= 2.0 / 20.0 (STRICT — never silently skipped!)
        found_eng07, eng07_node = find_nested_key(doc, "ENG_07_AI_VIDEO_SPOKE")
        self.assertTrue(
            found_eng07,
            f"[F01] Scorecard JSON missing ENG_07_AI_VIDEO_SPOKE engine node; keys={sorted(doc.keys())}",
        )
        if isinstance(eng07_node, (int, float)) and not isinstance(eng07_node, bool):
            eng07_pts: float | None = float(eng07_node)
        elif isinstance(eng07_node, dict):
            eng07_pts = find_nested_numeric(eng07_node, "pts_awarded", "score", "points", "earned", "pts")
        else:
            eng07_pts = None
        if eng07_pts is None:
            eng07_pts = find_nested_numeric(doc, "eng07_video_pts_capped")
        self.assertIsNotNone(
            eng07_pts,
            f"[F01] Could not extract numeric ENG_07 points from node {eng07_node!r} or doc['score_breakdown']",
        )
        assert eng07_pts is not None
        self.assertLessEqual(
            eng07_pts,
            2.0,
            f"[F01] ENG_07_AI_VIDEO_SPOKE MUST be hard-capped <= 2.0/20 pts, got {eng07_pts}",
        )

    def test_f01_scorecard_balanced_10_engine_week_achieves_grade_a_with_eng07_capped(self) -> None:
        sc_mod = import_module_safe(SCORECARD_SCRIPT, self, feature="F01")
        doc = invoke_scorecard_evaluator(
            sc_mod,
            self,
            feature="F01",
            **make_balanced_grade_a_scorecard_inputs(),
        )
        final_grade = str(doc.get("final_grade") or doc.get("effective_grade") or "")
        ceiling = str(doc.get("recommended_grade_ceiling") or "")
        self.assertIn(
            final_grade,
            ("A-", "A", "A+"),
            f"[F01] High-velocity balanced 10-engine week MUST be able to achieve Grade A, got final_grade={final_grade!r} (score={doc.get('final_kpi_score')}, active_caps={doc.get('active_caps')})",
        )
        self.assertIn(
            ceiling,
            ("A", "A+"),
            f"[F01] Balanced 10-engine week must have uncapped ceiling 'A'/'A+', got {ceiling!r}",
        )
        caps = extract_scorecard_caps(doc)
        for flag in (
            "zero_ops_output_24h",
            "zero_micro_ui_cap_violated_24h",
            "single_channel_concentration_violated_7d",
            "video_tunnel_vision_violated_24h",
            "stagnation_auto_pivot_triggered",
            "reputation_anti_slop_breaker_tripped",
            "weekly_ship_loudly_missed_7d",
        ):
            self.assertFalse(
                caps.get(flag),
                f"[F01] Balanced 10-engine week unexpectedly tripped hard cap '{flag}': {caps}",
            )
        # Even with 6 video commits in the synthetic week, ENG_07 MUST remain <= 2.0/20 pts!
        found_eng07, eng07_node = find_nested_key(doc, "ENG_07_AI_VIDEO_SPOKE")
        self.assertTrue(found_eng07)
        eng07_pts = (
            find_nested_numeric(eng07_node, "pts_awarded", "score", "points", "earned", "pts")
            if isinstance(eng07_node, dict)
            else find_nested_numeric(doc, "eng07_video_pts_capped")
        )
        self.assertIsNotNone(eng07_pts)
        assert eng07_pts is not None
        self.assertLessEqual(
            eng07_pts,
            2.0,
            f"[F01] ENG_07 exceeded 2.0/20 cap under 6 video commits: got {eng07_pts}",
        )
        self.assertEqual(find_nested_numeric(doc, "m_diversity"), 1.0)
        self.assertEqual(find_nested_numeric(doc, "m_reputation"), 1.0)
        self.assertEqual(find_nested_numeric(doc, "m_experiment_closure"), 1.0)

    def test_f01_scorecard_committed_json_and_markdown_exist_and_zero_pii(self) -> None:
        doc = read_json_required(SCORECARD_JSON, self, feature="F01", desc="committed scorecard JSON")
        md = read_text_required(SCORECARD_MD, self, feature="F01", desc="committed scorecard Markdown")
        self.assertIsInstance(doc, dict)
        self.assertGreaterEqual(len(md.strip()), 200, "[F01] docs/opc-cro-coo-scorecard.md unexpectedly short")
        scan_no_secrets_or_pii(json.dumps(doc, ensure_ascii=False), self, feature="F01", context=str(SCORECARD_JSON))
        scan_no_secrets_or_pii(md, self, feature="F01", context=str(SCORECARD_MD))
        for eng_id in OPS_ENGINE_IDS:
            self.assertIn(eng_id, json.dumps(doc), f"[F01] data/opc-cro-coo-scorecard.json missing {eng_id}")

    def test_f01_scorecard_video_cap_and_balanced_grade_a_documented_in_markdown(self) -> None:
        md = read_text_required(SCORECARD_MD, self, feature="F01", desc="committed scorecard Markdown")
        self.assertTrue(
            any(tok in md for tok in ("ENG_01", "ENG_07", "ENG_10")),
            "[F01] docs/opc-cro-coo-scorecard.md must render 10-engine breakdown",
        )
        self.assertTrue(
            any(tok in md.lower() for tok in ("multiplicative", "m_diversity", "final_kpi_score", "hard cap", "grade")),
            "[F01] docs/opc-cro-coo-scorecard.md must surface multiplicative KPI & grade-cap summary",
        )

    # ------------------------------------------------------------------
    # F02 — Closed-Loop T+1 / T+3 / T+7 Experiment Attribution Ledger
    # ------------------------------------------------------------------
    def test_f02_experiment_ledger_cli_selftest_passes(self) -> None:
        proc = run_python_script(LEDGER_SCRIPT, ["--selftest"], tc=self, feature="F02")
        combined = (proc.stdout + "\n" + proc.stderr).lower()
        self.assertTrue(
            "ok" in combined or "pass" in combined,
            f"[F02] opc_experiment_ledger.py --selftest exited 0 without ok/pass summary: {combined[:400]}",
        )

    def test_f02_experiment_ledger_supports_isolated_register_and_grade_due(self) -> None:
        require_file(LEDGER_SCRIPT, self, feature="F02", desc="experiment ledger CLI")
        help_txt = check_cli_help_flags(LEDGER_SCRIPT)
        self.assertIn("--register", help_txt, "[F02] opc_experiment_ledger.py CLI must expose --register <json>")
        self.assertIn("--grade-due", help_txt, "[F02] opc_experiment_ledger.py CLI must expose --grade-due")

        before_live = LEDGER_JSONL.read_bytes() if LEDGER_JSONL.is_file() else None
        before_live_md = LEDGER_MD.read_bytes() if LEDGER_MD.is_file() else None
        before_bets = BET_OUTCOMES_JSONL.read_bytes() if BET_OUTCOMES_JSONL.is_file() else None

        with tempfile.TemporaryDirectory() as tmp:
            tmp_dir = Path(tmp)
            reg_payload = {
                "campaign_id": "exp-2026-w52-e2-profound-rescue-test",
                "engine_site": "E2_siteready_b2b",
                "ops_engine_id": "ENG_08_COMPETITOR_VACUUM",
                "channel_pillar": "ENG_08_COMPETITOR_VACUUM",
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
            reg_file = tmp_dir / "campaign.json"
            reg_file.write_text(json.dumps(reg_payload, indent=2), encoding="utf-8")

            iso = isolated_ledger_write_flags(help_txt, tmp_dir)
            self.assertIsNotNone(
                iso,
                f"[F02] opc_experiment_ledger.py MUST expose isolated output flags (e.g. --ledger-path & --md-path); help:\n{help_txt[:600]}",
            )
            assert iso is not None
            extra_args, temp_ledger = iso
            run_python_script(
                LEDGER_SCRIPT,
                ["--register", str(reg_file), "--write", *extra_args],
                tc=self,
                feature="F02",
            )
            run_python_script(
                LEDGER_SCRIPT,
                ["--grade-due", "--write", *extra_args],
                tc=self,
                feature="F02",
            )
            require_file(temp_ledger, self, feature="F02", desc="isolated temp ledger JSONL")
            lines = [ln for ln in temp_ledger.read_text(encoding="utf-8").splitlines() if ln.strip()]
            self.assertGreaterEqual(len(lines), 1, "[F02] Registered campaign not persisted in temp ledger")
            rec = json.loads(lines[-1])
            self.assertEqual(rec.get("campaign_id"), "exp-2026-w52-e2-profound-rescue-test")
            self.assertEqual(rec.get("ops_engine_id"), "ENG_08_COMPETITOR_VACUUM")
            chk = rec.get("checkpoints") or {}
            self.assertIsInstance(chk, dict)
            for win_key in ("t1", "t3", "t7"):
                self.assertIsNotNone(
                    chk.get(win_key),
                    f"[F02] --grade-due failed to populate checkpoint '{win_key}' for 8-day-old campaign: {chk}",
                )
            self.assertIn(
                rec.get("verdict"),
                ("WIN", "FLAT", "KILL"),
                f"[F02] --grade-due failed to resolve T+7 verdict in WIN/FLAT/KILL: {rec.get('verdict')!r}",
            )

        after_live = LEDGER_JSONL.read_bytes() if LEDGER_JSONL.is_file() else None
        after_live_md = LEDGER_MD.read_bytes() if LEDGER_MD.is_file() else None
        after_bets = BET_OUTCOMES_JSONL.read_bytes() if BET_OUTCOMES_JSONL.is_file() else None
        self.assertEqual(before_live, after_live, "[F02] Test must NEVER mutate live data/opc-experiment-ledger.jsonl")
        self.assertEqual(before_live_md, after_live_md, "[F02] Test must NEVER mutate live docs/opc-experiment-ledger.md")
        self.assertEqual(before_bets, after_bets, "[F02] Ledger MUST stay strictly isolated from bet-outcomes.jsonl")

    def test_f02_experiment_ledger_committed_artifacts_valid_and_isolated_from_bet_outcomes(self) -> None:
        raw_jsonl = read_text_required(LEDGER_JSONL, self, feature="F02", desc="experiment ledger JSONL")
        raw_md = read_text_required(LEDGER_MD, self, feature="F02", desc="experiment ledger Markdown")
        self.assertGreaterEqual(len(raw_md.strip()), 80, "[F02] docs/opc-experiment-ledger.md is unexpectedly empty")
        scan_no_secrets_or_pii(raw_jsonl, self, feature="F02", context=str(LEDGER_JSONL))
        scan_no_secrets_or_pii(raw_md, self, feature="F02", context=str(LEDGER_MD))

        seen_ids: set[str] = set()
        non_empty_lines = [ln for ln in raw_jsonl.splitlines() if ln.strip()]
        self.assertGreaterEqual(
            len(non_empty_lines),
            1,
            "[F02/M5] data/opc-experiment-ledger.jsonl must contain >=1 real registered campaign (intentional M5 Launch #1 gate)",
        )
        for idx, line in enumerate(non_empty_lines, start=1):
            try:
                obj = json.loads(line)
            except json.JSONDecodeError as exc:
                self.fail(f"[F02] Corrupt JSON on line {idx} of {LEDGER_JSONL}: {exc}")
            self.assertIsInstance(obj, dict, f"[F02] Line {idx} of {LEDGER_JSONL} must be JSON object")
            cid = str(obj.get("campaign_id") or "")
            self.assertTrue(cid, f"[F02] Line {idx} of {LEDGER_JSONL} missing campaign_id")
            self.assertNotIn(cid, seen_ids, f"[F02] Duplicate campaign_id '{cid}' in {LEDGER_JSONL}")
            seen_ids.add(cid)
            for req in ("shipped_utc", "target_url_or_asset"):
                self.assertIn(req, obj, f"[F02] Line {idx} ({cid}) missing required key '{req}'")

        # Confirm bet-outcomes.jsonl remains intact with its own schema (bet_id, not campaign_id)
        bet_lines = [ln for ln in read_text_required(BET_OUTCOMES_JSONL, self, feature="F02").splitlines() if ln.strip()]
        self.assertGreaterEqual(len(bet_lines), 200, "[F02] bet-outcomes.jsonl unexpectedly truncated")
        first_bet = json.loads(bet_lines[0])
        self.assertIn("bet_id", first_bet, "[F02] bet-outcomes.jsonl schema corrupted")
        self.assertNotIn("campaign_id", first_bet, "[F02] Experiment ledger leaked into bet-outcomes.jsonl")

    def test_f02_experiment_ledger_t7_auto_grading_win_flat_kill_outcomes(self) -> None:
        led_mod = import_module_safe(LEDGER_SCRIPT, self, feature="F02")
        self.assertTrue(
            callable(getattr(led_mod, "grade_due_experiments", None)),
            "[F02] opc_experiment_ledger.py must expose callable grade_due_experiments()",
        )
        now = dt.datetime(2026, 12, 22, 12, 0, 0, tzinfo=dt.timezone.utc)
        shipped_8d_ago = "2026-12-14T12:00:00Z"

        def _rec(cid: str, engine_site: str, base_exp: float, base_conv: float = 0.0) -> dict[str, Any]:
            return {
                "campaign_id": cid,
                "engine_site": engine_site,
                "ops_engine_id": "ENG_04_OSS_LEADERBOARDS",
                "channel_pillar": "ENG_04_OSS_LEADERBOARDS",
                "shipped_utc": shipped_8d_ago,
                "target_url_or_asset": "https://siteready.agiscorecard.com/benchmarks",
                "baseline_t0": {
                    "external_engaged_7d": base_exp,
                    "verified_conversions_7d": base_conv,
                    "verified_ide_calls_7d": 0.0,
                    "badge_verified_7d": 0.0,
                    "paid_orders_7d": 0.0,
                },
            }

        # Case A: +30% lift -> WIN
        tel_win_lift = {"ga4_truth": {"engines": {"E4_buysomething_sourceradar": {"external_7d": {"engagedSessions": 26}}}}, "cmo": {}}
        out_a = led_mod.grade_due_experiments([_rec("c-win-lift", "E4_buysomething_sourceradar", 20.0)], tel_win_lift, now_utc=now)[0]
        self.assertEqual(out_a["verdict"], "WIN", f"[F02] +30% human lift must grade WIN: {out_a}")
        self.assertEqual(out_a["recommended_action"], "SCALE")

        # Case B: +0% lift with >= 1 verified conversion -> WIN
        tel_win_conv = {
            "ga4_truth": {"engines": {"E4_buysomething_sourceradar": {"external_7d": {"engagedSessions": 20}}}},
            "cmo": {"creem": {"summary": {"byPartition": {"buysomething": {"paidOrders": 1}}}}},
        }
        out_b = led_mod.grade_due_experiments([_rec("c-win-conv", "E4_buysomething_sourceradar", 20.0)], tel_win_conv, now_utc=now)[0]
        self.assertEqual(out_b["verdict"], "WIN", f"[F02] >=1 verified conversion at +0% lift must grade WIN: {out_b}")

        # Case C: +10% lift with 0 conversions -> FLAT
        tel_flat = {"ga4_truth": {"engines": {"E4_buysomething_sourceradar": {"external_7d": {"engagedSessions": 22}}}}, "cmo": {}}
        out_c = led_mod.grade_due_experiments([_rec("c-flat", "E4_buysomething_sourceradar", 20.0)], tel_flat, now_utc=now)[0]
        self.assertEqual(out_c["verdict"], "FLAT", f"[F02] +10% lift with 0 conversions must grade FLAT: {out_c}")

        # Case D: 0 exposures -> KILL
        tel_kill = {"ga4_truth": {"engines": {"E4_buysomething_sourceradar": {"external_7d": {"engagedSessions": 0}}}}, "cmo": {}}
        out_d = led_mod.grade_due_experiments([_rec("c-kill", "E4_buysomething_sourceradar", 20.0)], tel_kill, now_utc=now)[0]
        self.assertEqual(out_d["verdict"], "KILL", f"[F02] 0 exposures at T+7 must grade KILL: {out_d}")
        self.assertEqual(out_d["recommended_action"], "KILL_AND_PIVOT")


if __name__ == "__main__":
    unittest.main()
