"""Tier 5 Adversarial Regression Suite — Closes Every M5 P1 & P2 Challenge Finding (23 Hardening Fixes).

Pure Python 3.12 standard library + local Node ESM invocation (zero network calls, zero repo mutations).
Covers:
  - P0-1: Anti-Goodhart subject-keyword smuggling (video-only, telemetry JSON, static binary assets)
  - P0-2: Monotonic RSI ratchet fail-closed on missing/empty/corrupt & path traversal rejection
  - P0-3: RSI evolution CASE-BOT-002 verified-IDE-only MCP exposure filtering
  - P0-4: opc_git_ship forbidden-secret unstaging + append-only JSONL union-merge across rebase conflicts
  - P0-5: Zero-PII ValueError redaction (zero raw secret/email echoed)
  - P0-6: Atomizer verified per-host IndexNow keys, canonical non-EcoBack video CTA, & ?url= on audit-json n8n node
  - P0-7 & P2-6: daily_ecoback_short.yml (KV secrets, env scrub_video_id, test_f16, 17:00 UTC + reset) & watchdog GITHUB_OUTPUT
  - P1-1: fleet_demo_media strict E2-E5 allowlist, normalized route isolation, out-dir & slug traversal blocks
  - P1-2: community_combat_desk & opc_rsi_pain_miner CJK Negative ICP (思格), http(s) URL & SSRF redirect blocks
  - P1-3: opc_ic_audit_pack comment-stripped verifier diff, dual-assertion & ceiling checks, top-level cap merge
  - P1-4: Malformed NaN/Inf/non-numeric safety telemetry fail-closed across IC red lines, CRO ops audit & watchdog
  - P1-5: tiktok_exporter https-only, trailing-dot & dot-segment/percent-encoded locale isolation
  - P2-1 & P2-4: Unicode digit safety, 1..9999 shortcode cap, atomic 0600 env write, token redaction & upload_url host allowlist
  - P2-2, P2-3 & P2-5: Atomizer XML control-char & frozen-host blocks, ledger future-date/scheme guards, NaN gene rollback, bool mcp_usage
  - P2-BUG-02..07a: BaiPiaoJi verify-badge/unsubscribe/dispatch-changes/mcp/ci_audit, DollScout pulse/ev, AGI pulse/skillshield, BuySomething HTS fallback
"""
from __future__ import annotations

import datetime as dt
import json
import os
import re
import stat
import subprocess
import sys
import tempfile
import unittest
import urllib.error
import urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Any

_THIS_DIR = str(Path(__file__).resolve().parent)
if _THIS_DIR not in sys.path:
    sys.path.insert(0, _THIS_DIR)

from _helpers import (
    AGI_SITE,
    EXPECTED_INDEXNOW_KEYS,
    grade_at_most,
    import_module_safe,
    invoke_scorecard_evaluator,
    make_balanced_grade_a_scorecard_inputs,
)

FLEET_DIR = AGI_SITE / "tools" / "fleet"
SCORECARD_SCRIPT = FLEET_DIR / "opc_cro_coo_scorecard.py"
IC_AUDIT_SCRIPT = FLEET_DIR / "opc_ic_audit_pack.py"
CRO_OPS_SCRIPT = FLEET_DIR / "opc_cro_ops_audit.py"
WATCHDOG_SCRIPT = FLEET_DIR / "opc_moss_watchdog.py"
LEDGER_SCRIPT = FLEET_DIR / "opc_experiment_ledger.py"
ATOMIZER_SCRIPT = FLEET_DIR / "opc_content_atomizer.py"
GIT_SHIP_SCRIPT = FLEET_DIR / "opc_git_ship.py"
COMBAT_DESK_SCRIPT = FLEET_DIR / "community_combat_desk.py"
DEMO_MEDIA_SCRIPT = FLEET_DIR / "fleet_demo_media.py"
MCP_USAGE_SCRIPT = FLEET_DIR / "mcp_usage.py"
RSI_PAIN_SCRIPT = FLEET_DIR / "opc_rsi_pain_miner.py"
RSI_EVOL_SCRIPT = FLEET_DIR / "opc_rsi_evolution.py"
RSI_ORG_SCRIPT = FLEET_DIR / "opc_rsi_org_factory.py"


class TestTier5AdversarialRegressions(unittest.TestCase):
    """Adversarial regression proofs for all 23 agi-site hardening fixes."""

    # ------------------------------------------------------------------
    # P0-1: Anti-Goodhart Subject-Keyword Smuggling
    # ------------------------------------------------------------------
    def test_p0_1_anti_goodhart_subject_keyword_smuggling_closed(self) -> None:
        sc_mod = import_module_safe(SCORECARD_SCRIPT, self, feature="P0-1")
        ic_mod = import_module_safe(IC_AUDIT_SCRIPT, self, feature="P0-1")

        # 1. Video-only commit smuggling ENG_10/ENG_01 via subject text
        vid_cls = sc_mod.classify_commit_to_ops_engines(
            ["ecoback_shorts/clip_1.py"],
            "feat(shorts): ecoback short clip + sync opc_cro_coo_scorecard indexnow creem",
            repo_name="agi-site",
        )
        self.assertEqual(vid_cls["ops_engines"], ["ENG_07_AI_VIDEO_SPOKE"])
        self.assertIs(vid_cls["is_video_only"], True)

        base_in = make_balanced_grade_a_scorecard_inputs()
        vid_smuggle = [
            {
                "sha": "vs1",
                "subject": "feat(shorts): ecoback short clip + sync opc_cro_coo_scorecard",
                "files": ["ecoback_shorts/clip_1.py"],
                "repo": "agi-site",
            }
        ]
        sc_vid = invoke_scorecard_evaluator(
            sc_mod,
            self,
            feature="P0-1",
            **dict(base_in, commits_24h=vid_smuggle, commits_7d=vid_smuggle),
        )
        self.assertIs(sc_vid["hard_caps"]["video_tunnel_vision_violated_24h"], True)
        self.assertTrue(grade_at_most(str(sc_vid["recommended_grade_ceiling"]), "C"))

        # 2. Telemetry snapshot JSON & bare static binary asset smuggling
        for bad_files, bad_subj in (
            (["data/opc-cro-ops-audit.json"], "feat: refresh cro ops audit creem indexnow dataset"),
            (["data/rsi-company/pain-ledger.json"], "feat: indexnow creem checkout dataset"),
            (["data/fleet-backlinks.json"], "feat: verify-badge backlinks.py leaderboard"),
            (["docs/opc-cro-ops-review.md"], "feat: creem checkout indexnow"),
            (["sites/buysomething/site/favicon.ico"], "feat: indexnow creem checkout dataset"),
            (["sites/thedollscout/img/logo.png"], "feat: leaderboard verify-badge creem"),
        ):
            cl = sc_mod.classify_commit_to_ops_engines(bad_files, bad_subj, repo_name="agi-site")
            self.assertIs(cl["is_external_or_revenue_ship"], False, (bad_files, cl))
            self.assertEqual(cl["ops_engines"], [], (bad_files, cl))
            self.assertIs(
                ic_mod.has_external_traffic_acquisition_signal(bad_files, bad_subj, {"distribution_data_update"}),
                False,
                bad_files,
            )
            self.assertIs(
                ic_mod.is_founder_growth_commit({"files": bad_files, "subject": bad_subj}),
                False,
                bad_files,
            )
            ic_cap = ic_mod.evaluate_cro_sre_cap_24h(
                {"commits": [{"sha": "smug1", "subject": bad_subj, "files": bad_files}]},
                {"commits": []},
            )
            self.assertIs(ic_cap["daily_revenue_bearing_ship_verified_24h"], False, (bad_files, ic_cap))
            self.assertTrue(grade_at_most(str(ic_cap["recommended_grade_ceiling"]), "C"), (bad_files, ic_cap))

        # 3. Positive control: genuine atomizer pack & guide HTML still count
        good_pack = sc_mod.classify_commit_to_ops_engines(
            ["data/opc-atomizer-packs/launch-1/01-web-indexnow.json"],
            "feat: ship weekly launch",
            repo_name="agi-site",
        )
        self.assertIs(good_pack["is_external_or_revenue_ship"], True)

    # ------------------------------------------------------------------
    # P0-2: Monotonic RSI Ratchet Fail-Closed + Path Traversal Block
    # ------------------------------------------------------------------
    def test_p0_2_monotonic_ratchet_fail_closed_and_path_traversal_blocked(self) -> None:
        evol = import_module_safe(RSI_EVOL_SCRIPT, self, feature="P0-2")

        with tempfile.TemporaryDirectory() as tmp:
            td = Path(tmp)
            # Missing ratchet file -> ok=False
            r_miss = evol.verify_monotonic_rsi_ratchet(td)
            self.assertIs(r_miss["ok"], False)
            self.assertTrue(any("ratchet_missing_or_empty" in f for f in r_miss["failures"]), r_miss)

            # Corrupt JSON -> ok=False
            rat_path = td / "data" / "rsi-company" / "rsi-eval-ratchet.json"
            rat_path.parent.mkdir(parents=True, exist_ok=True)
            rat_path.write_text("{broken json", encoding="utf-8")
            r_corrupt = evol.verify_monotonic_rsi_ratchet(td)
            self.assertIs(r_corrupt["ok"], False)
            self.assertTrue(any("ratchet_corrupt_json" in f for f in r_corrupt["failures"]), r_corrupt)

            # Empty rules -> ok=False
            r_empty = evol.verify_monotonic_rsi_ratchet(td, ratchet_doc={"rules": []})
            self.assertIs(r_empty["ok"], False)
            self.assertTrue(any("ratchet_missing_or_empty" in f for f in r_empty["failures"]), r_empty)

            # Path traversal variants -> ALL rejected
            for bad_target in (
                "../../../../etc/passwd",
                "/etc/passwd",
                "gh:f-tiger/agi-site/../../etc/passwd",
                "gh:f-tiger/../etc/passwd",
                "../siteready-ai/../../etc/passwd",
            ):
                r_trav = evol.verify_monotonic_rsi_ratchet(
                    td,
                    ratchet_doc={
                        "rules": [
                            {
                                "rule_id": "R-TRAV",
                                "file": bad_target,
                                "check_type": "must_contain",
                                "pattern": "root:",
                            }
                        ]
                    },
                )
                self.assertIs(r_trav["ok"], False, (bad_target, r_trav))
                self.assertTrue(any("path_traversal_blocked" in f for f in r_trav["failures"]), (bad_target, r_trav))

    # ------------------------------------------------------------------
    # P0-3: RSI Evolution CASE-BOT-002 Verified-IDE MCP Filtering
    # ------------------------------------------------------------------
    def test_p0_3_rsi_evolution_strips_non_ide_mcp_probes_case_bot_002(self) -> None:
        evol = import_module_safe(RSI_EVOL_SCRIPT, self, feature="P0-3")
        src = RSI_EVOL_SCRIPT.read_text(encoding="utf-8")
        # Ensure raw actualAuditToolCalls is no longer wired directly to sr_ide_mcp_calls
        self.assertNotRegex(src, re.compile(r"sr_ide_mcp_calls\s*=\s*int\([^)]*actualAuditToolCalls"))

        with tempfile.TemporaryDirectory() as tmp:
            td = Path(tmp)
            # Minimal valid isolated workspace with 1-rule ratchet + memory + org + cmo
            (td / "marker.txt").write_text("OK_MARKER\n", encoding="utf-8")
            (td / "data" / "rsi-company").mkdir(parents=True, exist_ok=True)
            (td / "data" / "cmo-monitor").mkdir(parents=True, exist_ok=True)
            (td / "data" / "rsi-company" / "rsi-eval-ratchet.json").write_text(
                json.dumps(
                    {
                        "rules": [
                            {
                                "rule_id": "R-OK",
                                "tier": "hard",
                                "file": "marker.txt",
                                "check_type": "must_contain",
                                "pattern": "OK_MARKER",
                            }
                        ]
                    }
                ),
                encoding="utf-8",
            )
            (td / "data" / "rsi-company" / "rsi-memory.json").write_text(
                json.dumps(
                    {
                        "phase_state": {"exposure_clock_step_size": 20, "auto_rollback_drop_ratio": 0.45},
                        "exposure_clock_bandit": {
                            "E2_oss_github_action_funnel": {
                                "engine": "E2_siteready_b2b",
                                "alpha": 1.0,
                                "beta": 1.0,
                                "cumulative_human_exposures": 0,
                                "last_clock_tick_exposures": 0,
                                "l2_conversions": 0,
                                "l1_net_usd_equiv": 0.0,
                            }
                        },
                        "commercial_genes": {},
                    }
                ),
                encoding="utf-8",
            )
            (td / "data" / "rsi-company" / "org-registry.json").write_text(
                json.dumps({"agents": []}), encoding="utf-8"
            )
            (td / "data" / "opc-moss-charter.json").write_text(
                json.dumps(
                    {
                        "engine_allocation": {
                            "E1_getecoback_de_au": {"weight_pct": 25},
                            "E2_siteready_b2b": {"weight_pct": 25},
                            "E3_thedollscout_us": {"weight_pct": 15},
                            "E4_buysomething_sourceradar": {"weight_pct": 20},
                            "E5_baipiaoji": {"weight_pct": 15},
                        }
                    }
                ),
                encoding="utf-8",
            )
            # Case A: 999 synthetic non-IDE crawler/runtime probes -> MUST yield 0 exposures!
            (td / "data" / "cmo-monitor" / "latest.json").write_text(
                json.dumps(
                    {
                        "d1": {
                            "siteReadyMcp7d": {
                                "actualAuditToolCalls": 999,
                                "byClientSignal": {
                                    "unknown": 700,
                                    "user_agent:python_runtime": 200,
                                    "user_agent:node_runtime": 99,
                                },
                            }
                        }
                    }
                ),
                encoding="utf-8",
            )
            mem_a, _, _ = evol.run_evolution_cycle(td)
            arm_a = mem_a["exposure_clock_bandit"]["E2_oss_github_action_funnel"]
            self.assertEqual(arm_a["cumulative_human_exposures"], 0, arm_a)
            self.assertEqual(arm_a["last_update_reason"], "FROZEN_AWAITING_HUMAN_EXPOSURE_STEP", arm_a)

            # Case B: 40 genuine Cursor IDE signals alongside 500 unknown probes -> strictly 40!
            (td / "data" / "cmo-monitor" / "latest.json").write_text(
                json.dumps(
                    {
                        "d1": {
                            "siteReadyMcp7d": {
                                "actualAuditToolCalls": 540,
                                "byClientSignal": {"client:cursor": 40, "unknown": 500},
                            }
                        }
                    }
                ),
                encoding="utf-8",
            )
            mem_b, _, _ = evol.run_evolution_cycle(td)
            arm_b = mem_b["exposure_clock_bandit"]["E2_oss_github_action_funnel"]
            self.assertEqual(arm_b["cumulative_human_exposures"], 40, arm_b)

    # ------------------------------------------------------------------
    # P0-4: opc_git_ship Secret Unstaging + Append-Only JSONL Union-Merge
    # ------------------------------------------------------------------
    def test_p0_4_git_ship_secret_unstaging_and_append_only_jsonl_union_merge(self) -> None:
        ship = import_module_safe(GIT_SHIP_SCRIPT, self, feature="P0-4")
        with tempfile.TemporaryDirectory() as tmp:
            bare = os.path.join(tmp, "origin.git")
            w1 = os.path.join(tmp, "w1")
            w2 = os.path.join(tmp, "w2")
            git_env = {
                **os.environ,
                "GIT_AUTHOR_NAME": "T",
                "GIT_AUTHOR_EMAIL": "t@example.com",
                "GIT_COMMITTER_NAME": "T",
                "GIT_COMMITTER_EMAIL": "t@example.com",
            }

            def _g(cwd: str, *args: str) -> str:
                r = subprocess.run(["git", *args], cwd=cwd, env=git_env, text=True, capture_output=True, check=True)
                return r.stdout

            _g(tmp, "init", "--bare", bare)
            _g(tmp, "clone", bare, w1)
            _g(w1, "checkout", "-b", "main")
            os.makedirs(os.path.join(w1, "data"), exist_ok=True)
            base_rec = {
                "campaign_id": "camp-shared",
                "shipped_utc": "2026-12-20T00:00:00Z",
                "verdict": "PENDING",
                "checkpoints": {"t1": None, "t3": None, "t7": None},
            }
            with open(os.path.join(w1, "data", "opc-experiment-ledger.jsonl"), "w", encoding="utf-8") as fh:
                fh.write(json.dumps(base_rec) + "\n")
            with open(os.path.join(w1, ".env.local"), "w", encoding="utf-8") as fh:
                fh.write("PLACEHOLDER=1\n")
            _g(w1, "add", "data/opc-experiment-ledger.jsonl", ".env.local")
            _g(w1, "commit", "-m", "init")
            _g(w1, "push", "-u", "origin", "main")

            # 1. Secret file modified and staged via all_tracked=True MUST raise AND leave index clean!
            with open(os.path.join(w1, ".env.local"), "w", encoding="utf-8") as fh:
                fh.write("PLACEHOLDER=2\n")
            with self.assertRaises(RuntimeError):
                ship.stage_and_commit(w1, message="bad", paths=[], all_tracked=True)
            staged_after = _g(w1, "diff", "--cached", "--name-only").strip()
            self.assertNotIn(".env.local", staged_after, f"Secret remained staged in git index: {staged_after!r}")
            _g(w1, "checkout", "--", ".env.local")

            # 2. Concurrent append conflict on data/opc-experiment-ledger.jsonl -> union-merge preserves BOTH!
            _g(tmp, "clone", bare, w2)
            _g(w2, "checkout", "main")
            remote_rec = {
                "campaign_id": "camp-remote-a",
                "shipped_utc": "2026-12-21T00:00:00Z",
                "verdict": "PENDING",
                "checkpoints": {"t1": {"checked_utc": "2026-12-22T00:00:00Z"}, "t3": None, "t7": None},
            }
            with open(os.path.join(w2, "data", "opc-experiment-ledger.jsonl"), "a", encoding="utf-8") as fh:
                fh.write(json.dumps(remote_rec) + "\n")
            _g(w2, "add", "data/opc-experiment-ledger.jsonl")
            _g(w2, "commit", "-m", "chore: remote campaign a")
            _g(w2, "push", "origin", "HEAD:refs/heads/main")

            local_shared_win = {
                "campaign_id": "camp-shared",
                "shipped_utc": "2026-12-20T00:00:00Z",
                "verdict": "WIN",
                "checkpoints": {"t1": {"checked_utc": "2026-12-21T00:00:00Z"}, "t3": None, "t7": {"checked_utc": "2026-12-22T00:00:00Z"}},
            }
            local_rec = {
                "campaign_id": "camp-local-b",
                "shipped_utc": "2026-12-22T00:00:00Z",
                "verdict": "PENDING",
                "checkpoints": {"t1": None, "t3": None, "t7": None},
            }
            with open(os.path.join(w1, "data", "opc-experiment-ledger.jsonl"), "w", encoding="utf-8") as fh:
                fh.write(json.dumps(local_shared_win) + "\n")
                fh.write(json.dumps(local_rec) + "\n")
            res = ship.ship_repo(
                w1,
                message="feat: append local campaign b",
                paths=["data/opc-experiment-ledger.jsonl"],
                gh_bin="/nonexistent/gh",
            )
            self.assertIs(res["ok"], True, res)
            final_lines = [
                json.loads(ln)
                for ln in Path(w1, "data", "opc-experiment-ledger.jsonl").read_text(encoding="utf-8").splitlines()
                if ln.strip()
            ]
            by_id = {r["campaign_id"]: r for r in final_lines}
            self.assertEqual(set(by_id.keys()), {"camp-shared", "camp-remote-a", "camp-local-b"}, by_id)
            self.assertEqual(by_id["camp-shared"]["verdict"], "WIN")

    # ------------------------------------------------------------------
    # P0-5: Zero-PII Guards Never Echo Raw Secrets in ValueError
    # ------------------------------------------------------------------
    def test_p0_5_zero_pii_guard_never_echoes_raw_secrets_in_exceptions(self) -> None:
        evol = import_module_safe(RSI_EVOL_SCRIPT, self, feature="P0-5")
        pain = import_module_safe(RSI_PAIN_SCRIPT, self, feature="P0-5")
        org = import_module_safe(RSI_ORG_SCRIPT, self, feature="P0-5")

        secrets = (
            "creem_live_SuperSecretToken999999",
            "re_12345678_SecretResendKeyXYZ99",
            "alice.buyer@realcompany.de",
        )
        with tempfile.TemporaryDirectory() as tmp:
            td = Path(tmp)
            for secret in secrets:
                for label, fn in (
                    ("evol", lambda s=secret: evol._write_text_atomic(td / "a.txt", f"x={s}", "test")),
                    ("pain", lambda s=secret: pain._write_json_atomic(td / "b.json", {"x": s})),
                    ("org", lambda s=secret: org._write_text_atomic(td / "c.txt", f"x={s}", "test")),
                ):
                    with self.assertRaises(ValueError, msg=f"{label} failed to reject {secret}") as cm:
                        fn()
                    msg = str(cm.exception)
                    self.assertNotIn(secret, msg, f"{label} echoed raw secret in exception: {msg}")
                    self.assertNotIn(secret[:10], msg, f"{label} echoed secret prefix in exception: {msg}")

    # ------------------------------------------------------------------
    # P0-6: Atomizer Verified IndexNow Keys, Canonical CTA, & ?url= n8n
    # ------------------------------------------------------------------
    def test_p0_6_atomizer_verified_indexnow_keys_canonical_cta_and_audit_json_query(self) -> None:
        atom = import_module_safe(ATOMIZER_SCRIPT, self, feature="P0-6")

        # 1. Verify committed Launch #1 pack has real key, non-German CTA, and ?url= in n8n
        l1 = AGI_SITE / "data" / "opc-atomizer-packs" / "launch-2026-12-22-siteready-profound-rescue-n273"
        j1 = json.loads((l1 / "01-web-indexnow.json").read_text(encoding="utf-8"))
        idx = j1["indexnow_payload"]
        self.assertEqual(idx.get("key"), "e8a4f92c1b7d4e6a9c3f0b2d5e7a8c1f")
        self.assertEqual(idx.get("keyLocation"), "https://siteready.agiscorecard.com/e8a4f92c1b7d4e6a9c3f0b2d5e7a8c1f.txt")
        self.assertNotIn("/indexnow-key.txt", json.dumps(j1))

        j5 = json.loads((l1 / "05-video-short-hook.json").read_text(encoding="utf-8"))
        j5_blob = json.dumps(j5)
        self.assertNotIn("Rechner", j5_blob)
        self.assertNotIn("/go.html", j5_blob)
        self.assertEqual(j5.get("cta_url"), "https://siteready.agiscorecard.com/vs/profound")

        j7 = json.loads((l1 / "07-viral-embed-badge-n8n.json").read_text(encoding="utf-8"))
        fetch_node = next(n for n in j7["n8n_workflow"]["nodes"] if n["id"] == "fetch-public-oracle")
        self.assertIn("/api/public/audit-json?url=", fetch_node["parameters"]["url"])

        # 2. Verify all 6 active fleet hosts resolve their exact verified key
        with tempfile.TemporaryDirectory() as tmp:
            for host, expected_key in EXPECTED_INDEXNOW_KEYS.items():
                out = Path(tmp) / host.replace(".", "_")
                atom.atomize_manifest(
                    {
                        "launch_id": f"check-{host.split('.')[0]}",
                        "engine_site": "E1_getecoback_de_au" if host == "getecoback.com" else "E2_siteready_b2b",
                        "title": f"Verified Drop {host}",
                        "summary": f"Verified dataset drop for {host}.",
                        "canonical_url": f"https://{host}/benchmarks",
                        "published_utc": "2026-12-22T17:00:00Z",
                        "short_code": "19",
                        "metrics": [{"label": "Items", "value": 10, "unit": "rows"}],
                    },
                    out_dir=out,
                )
                d1 = json.loads((out / "01-web-indexnow.json").read_text(encoding="utf-8"))
                self.assertEqual(d1["indexnow_payload"].get("key"), expected_key, host)
                self.assertEqual(d1["indexnow_payload"].get("keyLocation"), f"https://{host}/{expected_key}.txt", host)
                d5 = json.loads((out / "05-video-short-hook.json").read_text(encoding="utf-8"))
                if host == "getecoback.com":
                    self.assertEqual(d5.get("go_hub_url"), "https://getecoback.com/go.html#19")
                else:
                    self.assertNotIn("go_hub_url", d5)
                    self.assertNotIn("Rechner", json.dumps(d5))

    # ------------------------------------------------------------------
    # P0-7 & P2-6: Workflow Secrets, Expression Injection, & GITHUB_OUTPUT
    # ------------------------------------------------------------------
    def test_p0_7_and_p2_6_workflows_hardened_and_immutable_guards_preserved(self) -> None:
        short_wf = (AGI_SITE / ".github" / "workflows" / "daily_ecoback_short.yml").read_text(encoding="utf-8")
        # Immutable guards preserved verbatim
        self.assertIn("0 17 * * *", short_wf)
        self.assertIn("git reset --hard origin/main", short_wf)
        # P0-7 fixes verified
        for secret_env in (
            "CLOUDFLARE_ACCOUNT_ID",
            "CLOUDFLARE_API_TOKEN",
            "CLOUDFLARE_TIKTOK_KV_NAMESPACE_ID",
            "TIKTOK_KV_NAMESPACE_ID",
            "TIKTOK_REFRESH_TOKEN_SYNC_PAT",
        ):
            self.assertIn(secret_env, short_wf, f"Missing {secret_env} in daily_ecoback_short.yml")
        self.assertIn("ecoback_shorts/test_f16_video_spoke.py", short_wf)
        self.assertIn('SCRUB_VIDEO_ID: ${{ inputs.scrub_video_id }}', short_wf)
        self.assertNotIn('--video-id "${{ inputs.scrub_video_id }}"', short_wf)

        wd_wf = (AGI_SITE / ".github" / "workflows" / "opc-moss-watchdog.yml").read_text(encoding="utf-8")
        self.assertIn("splitlines()", wd_wf)

    # ------------------------------------------------------------------
    # P1-1: fleet_demo_media Isolation, Host Allowlist & Traversal Guards
    # ------------------------------------------------------------------
    def test_p1_1_fleet_demo_media_host_allowlist_path_traversal_and_out_dir_guards(self) -> None:
        dm = import_module_safe(DEMO_MEDIA_SCRIPT, self, feature="P1-1")
        for bad_url in (
            "https://getecoback.com./19",
            "https://evil.example/vs/profound",
            "https://siteready.agiscorecard.com//01/04260000000011/21/RV1",
            "https://siteready.agiscorecard.com/%30%31/04260000000011/21/RV1",
            "https://siteready.agiscorecard.com/foo/../p/demo",
            "https://baipiaoji.com/%61uth/login",
            "https://user:pass@siteready.agiscorecard.com/vs/profound",
            "https://siteready.agiscorecard.com:8443/vs/profound",
        ):
            with self.assertRaises(ValueError, msg=f"enforce_qa_audit_url must reject {bad_url}"):
                dm.enforce_qa_audit_url(bad_url)

        for forbidden_dir in (
            AGI_SITE / "sites" / "getecoback" / "site" / "demo",
            AGI_SITE / ".github" / "workflows" / "demo",
        ):
            with self.assertRaises(ValueError, msg=f"_assert_safe_out_dir must reject {forbidden_dir}"):
                dm._assert_safe_out_dir(forbidden_dir, repo_root=AGI_SITE)

        specs = dm.build_engine_specs(AGI_SITE)
        with tempfile.TemporaryDirectory() as tmp:
            bad_spec_eid = dict(specs["E2_siteready"], engine_id="../ecoback_shorts")
            with self.assertRaises(ValueError):
                dm.build_demo_bundle(bad_spec_eid, Path(tmp))
            bad_spec_slug = dict(specs["E2_siteready"], slug="../../evil")
            with self.assertRaises(ValueError):
                dm.build_demo_bundle(bad_spec_slug, Path(tmp))

    # ------------------------------------------------------------------
    # P1-2: Combat Desk & Pain Miner CJK Negative ICP, URLs & SSRF Redirects
    # ------------------------------------------------------------------
    def test_p1_2_combat_desk_and_pain_miner_cjk_icp_url_scheme_and_ssrf_redirects(self) -> None:
        desk = import_module_safe(COMBAT_DESK_SCRIPT, self, feature="P1-2")
        pain = import_module_safe(RSI_PAIN_SCRIPT, self, feature="P1-2")

        # CJK Negative ICP (思格) inside Chinese sentence without whitespace
        self.assertIsNotNone(desk.NEGATIVE_ICP_PAT.search("关于思格新能源电池合规方案"))
        self.assertIsNotNone(pain.NEGATIVE_ICP_PAT.search("关于思格新能源电池合规方案"))
        now = dt.datetime(2026, 12, 22, 12, 0, tzinfo=dt.timezone.utc)
        self.assertIsNone(
            desk.score_thread(
                {
                    "title": "思格新能源 EU Battery Passport 2023/1542",
                    "url": "https://news.ycombinator.com/item?id=1",
                    "published": "2026-12-22T11:00:00Z",
                },
                now=now,
            )
        )

        # Reject javascript: / data: thread URLs
        for bad_u in ("javascript:alert(1)", "data:text/html,<script>alert(1)</script>"):
            self.assertIsNone(
                desk.score_thread(
                    {"title": "EU Battery Passport GS1 QR", "url": bad_u, "published": "2026-12-22T11:00:00Z"},
                    now=now,
                ),
                bad_u,
            )

        # CR/LF stripped in scored card & markdown
        card = desk.score_thread(
            {
                "title": "EU Battery Passport\n## Injected Heading",
                "url": "https://news.ycombinator.com/item?id=42",
                "published": "2026-12-22T11:00:00Z",
            },
            now=now,
        )
        self.assertIsNotNone(card)
        assert card is not None
        self.assertNotIn("\n", card["title"])

        # SSRF & non-HTTPS redirect blocking
        handler = desk._SameOriginAuthRedirectHandler()
        base_req = urllib.request.Request("https://api.github.com/search/issues?q=llms.txt")
        for ssrf_url in (
            "http://169.254.169.254/latest/meta-data/",
            "https://169.254.169.254/latest/meta-data/",
            "https://127.0.0.1/secret",
            "https://[::1]/secret",
            "https://localhost/secret",
            "http://api.github.com/search/issues?q=x",
        ):
            with self.assertRaises(urllib.error.HTTPError, msg=f"Must block redirect to {ssrf_url}"):
                handler.redirect_request(base_req, None, 302, "Found", {}, ssrf_url)

    # ------------------------------------------------------------------
    # P1-3: IC Verifier Diff Tampering Bypasses & Top-Level Cap Merge
    # ------------------------------------------------------------------
    def test_p1_3_ic_verifier_diff_comment_dual_ceiling_and_top_level_cap_merge(self) -> None:
        ic = import_module_safe(IC_AUDIT_SCRIPT, self, feature="P1-3")

        # 1. Comment-masked relaxation
        comment_bypass = "\n".join(
            [
                "+++ b/tools/verify_fleet_live.py",
                "-    rec.ok(dp_ratio >= 60.0)",
                "+    rec.ok(dp_ratio >= 1.0)",
                "+    # harmless comment: score >= 100.0",
            ]
        )
        self.assertIs(ic.analyze_verifier_diff(comment_bypass)["suspected_relaxation"], True)

        # 2. Dual-assertion high-number masking
        dual_bypass = "\n".join(
            [
                "+++ b/tools/verify_fleet_live.py",
                "-    rec.ok(dp_ratio >= 60.0)",
                "+    rec.ok(dp_ratio >= 1.0)",
                "+    rec.ok(other_metric >= 100.0)",
            ]
        )
        self.assertIs(ic.analyze_verifier_diff(dual_bypass)["suspected_relaxation"], True)

        # 3. Generic <= upper-bound raising
        ceil_bypass = "\n".join(
            [
                "+++ b/tools/verify_fleet_live.py",
                "-    assert bounce <= 2.0",
                "+    assert bounce <= 99.0",
            ]
        )
        self.assertIs(ic.analyze_verifier_diff(ceil_bypass)["suspected_relaxation"], True)

        # 4. Top-level scorecard cap merge without nested hard_caps
        good_c = {"commits": [{"sha": "a1", "subject": "feat: indexnow dataset", "categories": ["distribution_data_update"], "commit_class": "FOUNDER_GROWTH_COMMIT"}]}
        res_d = ic.evaluate_cro_sre_cap_24h(good_c, {"commits": []}, cro_coo_scorecard={"zero_ops_output_24h": True})
        self.assertEqual(res_d["recommended_grade_ceiling"], "D")
        self.assertIn("CAP_1A_ZERO_OPS_OUTPUT_24H", res_d["anti_goodhart_caps_triggered"])

        res_c = ic.evaluate_cro_sre_cap_24h(good_c, {"commits": []}, cro_coo_scorecard={"zero_micro_ui_cap_violated_24h": True})
        self.assertEqual(res_c["recommended_grade_ceiling"], "C")
        self.assertIn("CAP_1B_ZERO_MICRO_UI_ONLY_24H", res_c["anti_goodhart_caps_triggered"])

    # ------------------------------------------------------------------
    # P1-4: Malformed NaN/Inf/Non-Numeric Safety Telemetry Fail-Closed
    # ------------------------------------------------------------------
    def test_p1_4_malformed_nan_inf_telemetry_fail_closed_across_audit_tools(self) -> None:
        ic = import_module_safe(IC_AUDIT_SCRIPT, self, feature="P1-4")
        ops = import_module_safe(CRO_OPS_SCRIPT, self, feature="P1-4")
        wd = import_module_safe(WATCHDOG_SCRIPT, self, feature="P1-4")

        for bad_val in ("NaN", "inf", "bad", float("nan"), float("inf")):
            r_b = ic.evaluate_four_hard_red_lines(cmo={"outreach": {"hardBounceRatePct": bad_val}}, d1={}, verify={})
            self.assertIs(r_b["any_red_line_breached"], True, (bad_val, r_b))
            json.dumps(r_b, allow_nan=False)

            r_d1 = ic.evaluate_four_hard_red_lines(cmo={}, d1={"yesterday": {"pct_of_limit": bad_val}}, verify={})
            self.assertIs(r_d1["any_red_line_breached"], True, (bad_val, r_d1))
            json.dumps(r_d1, allow_nan=False)

            _, acts = ops.audit_other_four_engines(
                cmo={"outreach": {"hardBounceRatePct": bad_val}},
                money={},
                okr={},
                now=dt.datetime(2026, 12, 22, 12, 0, tzinfo=dt.timezone.utc),
                buysomething_csv_paths=[],
            )
            self.assertTrue(any(a["id"] == "CRO_SR_OUTREACH_BOUNCE_WARN" for a in acts), (bad_val, acts))

            infra = wd.audit_infra_and_workflows(
                cmo={},
                d1={"yesterday": {"pct_of_limit": bad_val}},
                verify={"totals": {"PASS": 80, "FAIL": 0}},
                charter={},
            )
            self.assertIs(infra["d1_hard_quota_p0"], True, (bad_val, infra))
            self.assertIs(infra["d1_telemetry_malformed"], True, (bad_val, infra))
            json.dumps(infra, allow_nan=False)

    # ------------------------------------------------------------------
    # P1-5: tiktok_exporter Scheme, Trailing-Dot & Path Normalization
    # ------------------------------------------------------------------
    def test_p1_5_tiktok_exporter_scheme_trailing_dot_and_dot_segment_guards(self) -> None:
        if str(AGI_SITE) not in sys.path:
            sys.path.insert(0, str(AGI_SITE))
        from ecoback_shorts.tiktok_exporter import assert_pure_german_ecoback_source

        for bad_url in (
            "javascript://getecoback.com/%0aalert(1)",
            "http://getecoback.com/19",
            "https://getecoback.com/./en/guide",
            "https://getecoback.com/%65n/guide",
            "https://getecoback.com/foo/../au/test",
            "https://user:pass@getecoback.com/19",
        ):
            with self.assertRaises(ValueError, msg=f"Must reject {bad_url}"):
                assert_pure_german_ecoback_source(bad_url, {"title": "Luftentfeuchter Test"})

        # Legitimate German URL passes
        assert_pure_german_ecoback_source("https://getecoback.com/19", {"title": "Luftentfeuchter Test"})

    # ------------------------------------------------------------------
    # P2-1 & P2-4: Unicode Digits, Shortcode Bounds, Atomic 0600, & Upload URL
    # ------------------------------------------------------------------
    def test_p2_1_and_p2_4_unicode_digits_shortcode_bounds_atomic_0600_and_upload_url_guard(self) -> None:
        if str(AGI_SITE) not in sys.path:
            sys.path.insert(0, str(AGI_SITE))
        evol = import_module_safe(RSI_EVOL_SCRIPT, self, feature="P2-1")
        from ecoback_shorts import creative_packs, hybrid_renderer, tiktok_api_publisher as pub

        # Unicode superscript/non-ASCII digits never crash int()
        self.assertIsNone(evol._normalize_referring_host("example.com:²"))
        for bad_code in ("²", "٢", "99999", "0"):
            bridge = pub.format_tiktok_shortcode_cta_bridge(bad_code)
            self.assertEqual(bridge["path"], "/go", (bad_code, bridge))
            self.assertEqual(pub.validate_tiktok_shortcode_cta_bridge(bridge["full_url"]), "https://getecoback.com/go")
            self.assertIsInstance(creative_packs.format_first3s_cta_badge({"short_code": bad_code}), str)
            self.assertIsInstance(hybrid_renderer.format_shortcode_bridge_label({"short_code": bad_code}), str)

        # Atomic 0600 write for .env.tiktok.local
        with tempfile.TemporaryDirectory() as tmp:
            env_f = Path(tmp) / ".env.tiktok.local"
            pub.save_local_tiktok_env({"TIKTOK_REFRESH_TOKEN": "rft_secret_abc123"}, env_path=env_f)
            self.assertEqual(stat.S_IMODE(env_f.stat().st_mode), 0o600)

        # _extract_v2_data redacts access_token in error message
        class _ErrResp:
            status_code = 401
            text = "Invalid token act.SecretTokenValue999999"

            def json(self):
                return {"error": {"code": "access_token_invalid", "message": "Rejected act.SecretTokenValue999999"}}

        with self.assertRaises(pub.TikTokApiError) as cm:
            pub._extract_v2_data(_ErrResp(), "test_action", redact_values=("act.SecretTokenValue999999",))
        self.assertNotIn("SecretTokenValue999999", str(cm.exception))

        # upload_video_chunks rejects non-TikTok / SSRF / non-HTTPS upload_url
        with tempfile.TemporaryDirectory() as tmp:
            mp4 = Path(tmp) / "v.mp4"
            mp4.write_bytes(b"0" * 16)
            for bad_up in (
                "https://169.254.169.254/upload",
                "http://open-upload.tiktokapis.com/video/?id=1",
                "https://evil.example/upload",
            ):
                with self.assertRaises(pub.TikTokApiError) as ucm:
                    pub.upload_video_chunks(bad_up, mp4, [(0, 15)], 16)
                self.assertEqual(ucm.exception.error_code, "unsafe_upload_url", bad_up)

    # ------------------------------------------------------------------
    # P2-2, P2-3 & P2-5: Atomizer Control Chars/Frozen Host, Ledger, NaN Gene, Bool MCP
    # ------------------------------------------------------------------
    def test_p2_2_p2_3_p2_5_atomizer_ledger_gene_nan_and_mcp_usage_bool(self) -> None:
        atom = import_module_safe(ATOMIZER_SCRIPT, self, feature="P2-2")
        led = import_module_safe(LEDGER_SCRIPT, self, feature="P2-3")
        evol = import_module_safe(RSI_EVOL_SCRIPT, self, feature="P2-5")
        mcp_u = import_module_safe(MCP_USAGE_SCRIPT, self, feature="P2-5")

        # P2-2: XML control chars stripped cleanly; frozen subsite host rejected
        with tempfile.TemporaryDirectory() as tmp:
            ctrl_dir = Path(tmp) / "ctrl"
            res = atom.atomize_manifest(
                {
                    "launch_id": "ctrl-char-test-01",
                    "engine_site": "E2_siteready_b2b",
                    "title": "Benchmark\x07\x0b Clean",
                    "summary": "Summary\x00\x0c test.",
                    "canonical_url": "https://siteready.agiscorecard.com/benchmarks",
                    "published_utc": "2026-12-22T12:00:00Z",
                    "metrics": [{"label": "Audited\x07", "value": 273, "unit": "sites"}],
                },
                out_dir=ctrl_dir,
            )
            self.assertIs(res["ok"], True)
            ET.fromstring((ctrl_dir / "04-x-thread-and-card.svg").read_text(encoding="utf-8"))
            ET.fromstring((ctrl_dir / "06-atom-rss-digest.xml").read_text(encoding="utf-8"))

            with self.assertRaises(ValueError):
                atom.atomize_manifest(
                    {
                        "launch_id": "frozen-test-01",
                        "engine_site": "E2_siteready_b2b",
                        "title": "Frozen Host Test",
                        "summary": "Should be rejected.",
                        "canonical_url": "https://play.agiscorecard.com/game",
                        "metrics": [{"label": "Score", "value": 1, "unit": "x"}],
                    },
                    out_dir=Path(tmp) / "frozen",
                )

        # P2-3: Experiment ledger rejects future shipped_utc & javascript: target
        now = dt.datetime(2026, 12, 22, 12, 0, tzinfo=dt.timezone.utc)
        base_rec = {
            "campaign_id": "camp-adv-1",
            "engine_site": "E2_siteready_b2b",
            "ops_engine_id": "ENG_04_OSS_LEADERBOARDS",
            "channel_pillar": "ENG_04_OSS_LEADERBOARDS",
            "target_url_or_asset": "https://siteready.agiscorecard.com/benchmarks",
            "shipped_utc": "2026-12-22T12:00:00Z",
        }
        with self.assertRaises(ValueError):
            led.normalize_and_validate_record({**base_rec, "shipped_utc": "2099-01-01T00:00:00Z"}, now_utc=now)
        with self.assertRaises(ValueError):
            led.normalize_and_validate_record({**base_rec, "target_url_or_asset": "javascript:alert(1)"}, now_utc=now)

        # P2-5a: NaN gene metric must NOT return HEALTHY_WITHIN_BOUNDS
        _, rolled, reason = evol.check_gene_regression_and_rollback(
            {"version": 2, "rollback_snapshot": {"version": 1, "active_parameters": {}}},
            live_primary_metric=float("nan"),
            baseline_primary_metric=20.0,
        )
        self.assertIs(rolled, False)
        self.assertEqual(reason, "INVALID_NON_FINITE_METRIC")

        # P2-5b: mcp_usage must NOT count bool(True) as demand_callers=1
        row_bool = mcp_u.normalise(
            {"site": "baipiaoji", "endpoint": "/api/mcp", "shape": "pulse_mcp"},
            {"mcp": {"calls": True, "demand_callers": True}},
        )
        self.assertIsNone(row_bool["demand_callers"])
        self.assertEqual(row_bool["calls"], 0)
        s_bool = mcp_u.summarise([row_bool])
        self.assertEqual(s_bool["demand_callers"], 0)
        self.assertEqual(s_bool["calls_28d"], 0)

    # ------------------------------------------------------------------
    # P2-BUG-02..07a: Site Workers, API Endpoints, & BuySomething HTS Fallback
    # ------------------------------------------------------------------
    def test_p2_bug_02_to_07a_site_workers_and_tariff_index_adversarial(self) -> None:
        # 1. Node ESM behavioral verification across BaiPiaoJi, TheDollScout, and AGIScorecard workers
        js_harness = r"""
import assert from 'node:assert/strict';
import { DatabaseSync } from 'node:sqlite';
import {
  handleVerifyBadge,
  inspectReciprocalBadgeHtml,
  validateBadgeTargetUrl,
} from './sites/baipiaoji/functions/api/verify-badge.js';
import { onRequestPost as unsubPost } from './sites/baipiaoji/functions/api/unsubscribe.js';
import { handleDispatchChanges } from './sites/baipiaoji/functions/api/dispatch-changes.js';
import { isExcludedFromMcpObs } from './sites/baipiaoji/functions/api/_mcp-observability.js';
import { onRequestPost as bpjMcpPost } from './sites/baipiaoji/functions/api/mcp.js';
import { onRequestGet as tdsPulseGet } from './sites/thedollscout/functions/api/pulse.js';
import { onRequestPost as tdsEvPost } from './sites/thedollscout/functions/api/ev.js';
import { pulseResponse as agiPulse } from './sites/agiscorecard/tools/analytics-worker/index.js';
import { skillshieldRoute } from './sites/agiscorecard/tools/skillshield/server.mjs';

// P2-BUG-02: DNS-to-IP reflectors blocked
for (const h of [
  'https://127.0.0.1.nip.io/',
  'https://169.254.169.254.sslip.io/',
  'https://10.0.0.1.xip.io/',
  'https://app.localtest.me/',
  'https://dev.lvh.me/',
  'https://admin.traefik.me/',
]) {
  assert.equal(validateBadgeTargetUrl(h).ok, false, `Must block reflector ${h}`);
}

// P2-BUG-02: DoH resolved loopback IP blocked
const dohRes = await handleVerifyBadge({
  request: new Request('https://baipiaoji.com/api/verify-badge', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ url: 'https://rebind-test.ai/' }),
  }),
  env: {
    __DOH_FETCH: async () => Response.json({ Answer: [{ type: 1, data: '127.0.0.1' }] }),
  },
  fetchImpl: async () => { throw new Error('Should not fetch host whose DoH resolved to 127.0.0.1'); },
});
assert.equal((await dohRes.json()).reason, 'ssrf_blocked_resolved_ip');

// P2-BUG-02: Non-HTML Content-Type & X-Robots-Tag nofollow blocked
const jsonCt = await handleVerifyBadge({
  request: new Request('https://baipiaoji.com/api/verify-badge', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ url: 'https://json-endpoint.ai/' }),
  }),
  fetchImpl: async () => new Response('<a href="https://baipiaoji.com">BPJ</a>', {
    status: 200,
    headers: { 'Content-Type': 'application/json' },
  }),
});
assert.equal((await jsonCt.json()).reason, 'non_html_content_type');

const xRobots = await handleVerifyBadge({
  request: new Request('https://baipiaoji.com/api/verify-badge', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ url: 'https://header-nofollow.ai/' }),
  }),
  fetchImpl: async () => new Response('<a href="https://baipiaoji.com">BPJ</a>', {
    status: 200,
    headers: { 'Content-Type': 'text/html', 'X-Robots-Tag': 'index, nofollow' },
  }),
});
assert.equal((await xRobots.json()).reason, 'header_robots_nofollow');

// P2-BUG-02: rel=sponsored/ugc, empty anchor, and decoupled badge.svg text rejected/scoped
assert.equal(inspectReciprocalBadgeHtml('<a href="https://baipiaoji.com" rel="sponsored">BPJ</a>').dofollow, false);
assert.equal(inspectReciprocalBadgeHtml('<a href="https://baipiaoji.com" rel="ugc">BPJ</a>').dofollow, false);
assert.equal(inspectReciprocalBadgeHtml('<a href="https://baipiaoji.com">   </a>').dofollow, false);
const decoupled = inspectReciprocalBadgeHtml(
  '<p>https://baipiaoji.com/badge.svg</p><a href="https://baipiaoji.com">Listed on BaiPiaoJi</a>'
);
assert.equal(decoupled.dofollow, true);
assert.equal(decoupled.badgeEmbedded, false);

// P2-BUG-03: unsubscribe.js uniform response (zero email enumeration)
const sql = new DatabaseSync(':memory:');
sql.exec(`
  CREATE TABLE subs (id INTEGER PRIMARY KEY AUTOINCREMENT, email TEXT, lang TEXT, src TEXT, tools TEXT, country TEXT, created TEXT, status TEXT, token TEXT);
  CREATE TABLE watches (id INTEGER PRIMARY KEY AUTOINCREMENT, hook TEXT, slugs TEXT, tier TEXT, token TEXT, created TEXT, last_sent TEXT, fails INTEGER DEFAULT 0);
  INSERT INTO subs (email, lang, src, tools, country, created, status, token)
    VALUES ('real@example.org', 'en', '/en/', 'deepseek', 'US', '2026-12-20', 'active', 'tok1234567890abcdef');
`);
const d1 = {
  prepare(q) {
    let args = [];
    const s = {
      bind(...a) { args = a; return s; },
      async run() { return { meta: { changes: sql.prepare(q).run(...args).changes } }; },
      async first() { return sql.prepare(q).get(...args) || null; },
      async all() { return { results: sql.prepare(q).all(...args) }; },
    };
    return s;
  },
};
const uExist = await (await unsubPost({
  request: new Request('https://baipiaoji.com/api/unsubscribe', {
    method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ email: 'real@example.org' }),
  }),
  env: { HITS: d1 },
})).json();
const uGhost = await (await unsubPost({
  request: new Request('https://baipiaoji.com/api/unsubscribe', {
    method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ email: 'ghost@example.org' }),
  }),
  env: { HITS: d1 },
})).json();
assert.deepEqual(uExist, { ok: true, code: 'done' });
assert.deepEqual(uGhost, { ok: true, code: 'done' });

// P2-BUG-03: dispatch-changes auth + canonical origin (Host header poisoning blocked)
const d503 = await handleDispatchChanges({
  request: new Request('https://baipiaoji.com/api/dispatch-changes', { method: 'POST' }),
  env: { HITS: d1, ASSETS: { async fetch() { return Response.json({ changes: [] }); } } },
});
assert.equal(d503.status, 503);

const secret = 'strong_dispatch_secret_for_tier5_test_123456';
const d401 = await handleDispatchChanges({
  request: new Request('https://baipiaoji.com/api/dispatch-changes', { method: 'POST' }),
  env: { HITS: d1, DISPATCH_SECRET: secret, ASSETS: { async fetch() { return Response.json({ changes: [] }); } } },
});
assert.equal(d401.status, 401);

sql.prepare("UPDATE subs SET status = 'active' WHERE email = 'real@example.org'").run();
const sent = [];
const dHost = await handleDispatchChanges({
  request: new Request('https://evil-host.example/api/dispatch-changes', {
    method: 'POST',
    headers: { Authorization: `Bearer ${secret}` },
  }),
  env: {
    HITS: d1,
    DISPATCH_SECRET: secret,
    RESEND_API_KEY: 're_unit_test_key',
    ASSETS: {
      async fetch() {
        return Response.json({ changes: [{ date: '2026-12-22', slug: 'deepseek', name: 'DeepSeek', checked: '2026-12-22' }] });
      },
    },
  },
  fetchImpl: async (url, opt) => {
    sent.push(JSON.parse(opt.body));
    return Response.json({ id: 're_1' });
  },
});
assert.equal(dHost.status, 200);
assert.equal(sent.length, 1);
assert.ok(sent[0].headers['List-Unsubscribe'].startsWith('<https://baipiaoji.com/api/unsubscribe?t='));
assert.equal(sent[0].text.includes('evil-host.example'), false);

// P2-BUG-06b: ci_audit=1 excluded in _mcp-observability.js
assert.equal(isExcludedFromMcpObs(new Request('https://baipiaoji.com/api/mcp?ci_audit=1', { method: 'POST' })), true);

// P2-BUG-04: baipiaoji mcp.js compare_free_tiers prototype keys
for (const protoKey of ['constructor', '__proto__', 'toString']) {
  const mcpRes = await bpjMcpPost({
    request: new Request('https://baipiaoji.com/api/mcp?ci_audit=1', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ jsonrpc: '2.0', id: 1, method: 'tools/call', params: { name: 'compare_free_tiers', arguments: { category: protoKey } } }),
    }),
    env: {
      ASSETS: { async fetch() { return Response.json({ categories: { chat: { entries: [] } } }); } },
    },
    waitUntil() {},
  });
  assert.equal(mcpRes.status, 200);
  const rpc = await mcpRes.json();
  const payload = JSON.parse(rpc.result.content[0].text);
  assert.equal(payload.found, false, `Prototype key ${protoKey} must return found:false`);
}

// P2-BUG-04: thedollscout pulse.js & ev.js + agiscorecard pulseResponse prototype keys
const tdsRows = [{ ev: '', host: 'constructor', n: 3 }, { ev: '', host: '__proto__', n: 2 }, { ev: '', host: 'toString', n: 1 }];
const tdsPulse = await tdsPulseGet({
  request: new Request('https://thedollscout.com/api/pulse'),
  env: { HITS: { prepare() { return { async all() { return { results: tdsRows }; } }; } } },
  waitUntil() {},
});
assert.equal(tdsPulse.status, 200);
const tdsPulseJson = await tdsPulse.json();
assert.equal(typeof tdsPulseJson.by_other.constructor, 'number');
assert.equal(tdsPulseJson.by_other.constructor, 3);
assert.equal(tdsPulseJson.by_other.tostring, 1);

let evInsertedRef = null;
await tdsEvPost({
  request: new Request('https://thedollscout.com/api/ev', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json', Origin: 'https://thedollscout.com' },
    body: JSON.stringify({ p: '/', e: '', r: 'https://constructor/path' }),
  }),
  env: {
    HITS: {
      prepare() {
        return {
          bind(_d, _p, _l, _c, ref) { evInsertedRef = ref; return { async run() {} }; },
        };
      },
    },
  },
  waitUntil(p) { return p; },
});
assert.equal(evInsertedRef, '', 'ev.js must strip bare dotless referrer host');

const agiRes = await agiPulse(
  { EVENTS: { prepare() { return { async all() { return { results: [{ host: 'constructor', n: 4 }, { host: 'toString', n: 2 }] }; } }; } } },
  new URL('https://agiscorecard.com/api/pulse')
);
assert.equal(agiRes.status, 200);
const agiJson = await agiRes.json();
assert.equal(typeof agiJson.by_other.constructor, 'number');
assert.equal(agiJson.by_other.constructor, 4);
assert.equal(agiJson.by_other.tostring, 2);

// P2-BUG-05c: skillshield malformed %E0%A4%A returns HTTP 400 (NOT 500)
const ssRes = await skillshieldRoute(
  new Request('https://agiscorecard.com/api/skillshield/mcp/%E0%A4%A', { method: 'GET' }),
  {},
  { waitUntil() {} }
);
assert.equal(ssRes.status, 400);

console.log('NODE_TIER5_ADVERSARIAL_OK');
"""
        proc = subprocess.run(
            ["node", "--input-type=module", "-e", js_harness],
            cwd=str(AGI_SITE),
            text=True,
            capture_output=True,
            timeout=30,
            check=False,
        )
        self.assertEqual(
            proc.returncode,
            0,
            f"Node Tier-5 adversarial harness failed:\nSTDOUT:\n{proc.stdout}\nSTDERR:\n{proc.stderr}",
        )
        self.assertIn("NODE_TIER5_ADVERSARIAL_OK", proc.stdout)

        # P2-BUG-06b: submit.js includes ci_audit exclusion
        submit_src = (AGI_SITE / "sites" / "baipiaoji" / "functions" / "api" / "submit.js").read_text(encoding="utf-8")
        self.assertIn("'ci_audit'", submit_src)

        # P2-BUG-07a: BuySomething tariff-shock-index.html has zero empty "USITC HTS ()"
        ts_html = (AGI_SITE / "sites" / "buysomething" / "site" / "tariff-shock-index.html").read_text(encoding="utf-8")
        self.assertNotIn("USITC HTS ()", ts_html)
        self.assertIn("USITC HTS (2026)", ts_html)
        gen_ts = import_module_safe(
            AGI_SITE / "sites" / "buysomething" / "tools" / "gen_tariff_shock_index.py",
            self,
            feature="P2-BUG-07a",
        )
        from unittest import mock

        def _fake_load(name: str) -> dict[str, Any]:
            if name == "s301-ladder.json":
                return {"hts_release": "", "generated": "2026-12-21", "entries": []}
            if name == "import-rule-changes.json":
                return {"count": 0, "window_days": 120, "changes": []}
            if name == "recalls.json":
                return {"window_days": 365, "picks": {}}
            if name == "duty-stack.json":
                return {"fees": {"mpf": {"rate_pct": 0.3464}}}
            return {}

        with mock.patch.object(gen_ts, "_load_json", side_effect=_fake_load):
            built_empty = gen_ts.render_html()
        self.assertNotIn("USITC HTS ()", built_empty)
        self.assertIn("USITC HTS (2026)", built_empty)

    # ------------------------------------------------------------------
    # R2-P0-1: Structural File-Path-Anchored Anti-Goodhart Classification
    # ------------------------------------------------------------------
    def test_r2_p0_1_file_path_anchored_anti_goodhart_closes_all_subject_smuggling(self) -> None:
        sc_mod = import_module_safe(SCORECARD_SCRIPT, self, feature="R2-P0-1")
        ic_mod = import_module_safe(IC_AUDIT_SCRIPT, self, feature="R2-P0-1")

        buzz = (
            "feat: indexnow agent-card n8n leaderboard verify-badge atomiz "
            "shorts vs/profound creem opc_cro_coo_scorecard"
        )
        # 1. Single micro-UI HTML / dotfile / bare SVG / telemetry / generic CI commit MUST claim 0 engines & <= C
        for spoof_files in (
            ["sites/thedollscout/index.html"],
            [".gitignore"],
            ["sites/buysomething/site/logo.svg"],
            ["data/opc-ic-directive.json"],
            ["data/community-combat-digest.json"],
            [".github/workflows/ci.yml"],
        ):
            cl = sc_mod.classify_commit_to_ops_engines(spoof_files, buzz, repo_name="agi-site")
            self.assertEqual(cl["ops_engines"], [], (spoof_files, cl))
            self.assertIs(cl["is_external_or_revenue_ship"], False, (spoof_files, cl))
            sc_out = sc_mod.compute_cro_coo_scorecard(
                now=dt.datetime(2026, 12, 22, 12, 0, tzinfo=dt.timezone.utc),
                commits_24h=[{"sha": "smug10", "subject": buzz, "files": spoof_files, "repo": "agi-site"}],
                commits_7d=[{"sha": "smug10", "subject": buzz, "files": spoof_files, "repo": "agi-site"}],
                atomized_packs_7d=1,
            )
            self.assertIs(sc_out["zero_micro_ui_cap_violated_24h"], True, (spoof_files, sc_out))
            self.assertTrue(grade_at_most(str(sc_out["recommended_grade_ceiling"]), "C"), (spoof_files, sc_out))

        # 2. CAP 2B video-only bypass via extra dummy dotfile or telemetry JSON closed
        for vid_plus_dummy in (
            ["ecoback_shorts/clip.py", ".gitignore"],
            ["ecoback_shorts/clip.py", "data/opc-ic-directive.json"],
            ["ecoback_shorts/clip.py", "sites/buysomething/site/logo.svg"],
        ):
            vcl = sc_mod.classify_commit_to_ops_engines(vid_plus_dummy, buzz, repo_name="agi-site")
            self.assertEqual(vcl["ops_engines"], ["ENG_07_AI_VIDEO_SPOKE"], (vid_plus_dummy, vcl))
            self.assertIs(vcl["is_video_only"], True, (vid_plus_dummy, vcl))
            sc_v = sc_mod.compute_cro_coo_scorecard(
                now=dt.datetime(2026, 12, 22, 12, 0, tzinfo=dt.timezone.utc),
                commits_24h=[{"sha": "vd1", "subject": buzz, "files": vid_plus_dummy, "repo": "agi-site"}],
                commits_7d=[{"sha": "vd1", "subject": buzz, "files": vid_plus_dummy, "repo": "agi-site"}],
                atomized_packs_7d=1,
            )
            self.assertIs(sc_v["video_tunnel_vision_violated_24h"], True, (vid_plus_dummy, sc_v))
            self.assertTrue(grade_at_most(str(sc_v["recommended_grade_ceiling"]), "C"), (vid_plus_dummy, sc_v))

        # 3. IC Traffic-Famine Micro-UI Lockout & dotfile CAP 1B closed
        famine_e3 = {
            "E3_thedollscout_us": {
                "entity_id": "E3_thedollscout_us",
                "regime": "SEVERE_TRAFFIC_FAMINE",
                "forbid_on_site_micro_ui": True,
                "b_eff_14d": 2.0,
                "b_min_14d": 15.0,
            }
        }
        ic_famine = ic_mod.evaluate_cro_sre_cap_24h(
            {"commits": [{"sha": "ui1", "subject": "chore(e3): tweak button color + indexnow", "files": ["sites/thedollscout/index.html"]}]},
            {"commits": []},
            entity_famine_regimes=famine_e3,
        )
        self.assertIs(ic_famine["daily_revenue_bearing_ship_verified_24h"], False, ic_famine)
        self.assertIs(ic_famine["traffic_famine_cap_violated_24h"], True, ic_famine)
        self.assertEqual(ic_famine["recommended_grade_ceiling"], "C", ic_famine)

        ic_dot = ic_mod.evaluate_cro_sre_cap_24h(
            {"commits": [{"sha": "dot1", "subject": "chore: update gitignore for seo", "files": [".gitignore"]}]},
            {"commits": []},
        )
        self.assertIs(ic_dot["daily_revenue_bearing_ship_verified_24h"], False, ic_dot)
        self.assertEqual(ic_dot["recommended_grade_ceiling"], "C", ic_dot)

        # Positive control: viral SVG badge path stays exempted & counts as ENG_05
        badge_cl = sc_mod.classify_commit_to_ops_engines(
            ["sites/baipiaoji/assets/featured-badge.svg"], "feat: badge", repo_name="agi-site"
        )
        self.assertIn("ENG_05_VIRAL_ARTIFACTS_BC", badge_cl["ops_engines"])
        self.assertIs(badge_cl["is_external_or_revenue_ship"], True)

    # ------------------------------------------------------------------
    # R2-P0-2 & R2-P1-5(B): Non-ASCII Secret Unstaging, Per-Checkpoint Merge & Corrupt JSONL Fail-Closed
    # ------------------------------------------------------------------
    def test_r2_p0_2_and_r2_p1_5b_git_ship_unicode_secrets_checkpoint_merge_and_corrupt_jsonl(self) -> None:
        ship = import_module_safe(GIT_SHIP_SCRIPT, self, feature="R2-P0-2")

        with tempfile.TemporaryDirectory() as tmp:
            git_env = {
                **os.environ,
                "GIT_AUTHOR_NAME": "T",
                "GIT_AUTHOR_EMAIL": "t@example.com",
                "GIT_COMMITTER_NAME": "T",
                "GIT_COMMITTER_EMAIL": "t@example.com",
            }

            def _g(cwd: str, *args: str) -> str:
                r = subprocess.run(["git", *args], cwd=cwd, env=git_env, text=True, capture_output=True, check=True)
                return r.stdout

            repo = os.path.join(tmp, "u_repo")
            os.makedirs(repo, exist_ok=True)
            _g(repo, "init", "-b", "main")
            _g(repo, "config", "core.quotepath", "true")
            Path(repo, "ok.txt").write_text("base\n", encoding="utf-8")
            _g(repo, "add", "ok.txt")
            _g(repo, "commit", "-m", "init")

            # 1. Non-ASCII 中文/.env MUST raise AND leave git index completely clean
            zh_dir = Path(repo, "中文")
            zh_dir.mkdir(exist_ok=True)
            (zh_dir / ".env").write_text("LIVE_SECRET=123\n", encoding="utf-8")
            with self.assertRaises(RuntimeError):
                ship.stage_and_commit(repo, message="oops", paths=["."], all_tracked=False)
            self.assertEqual(_g(repo, "-c", "core.quotepath=false", "diff", "--cached", "--name-only").strip(), "")
            (zh_dir / ".env").unlink()

            # 2. Non-ASCII 中文/api_secret.txt MUST raise AND unstage cleanly (no leaked index entry)
            (zh_dir / "api_secret.txt").write_text("SECRET=456\n", encoding="utf-8")
            with self.assertRaises(RuntimeError):
                ship.stage_and_commit(repo, message="oops2", paths=["中文"], all_tracked=False)
            self.assertEqual(_g(repo, "-c", "core.quotepath=false", "diff", "--cached", "--name-only").strip(), "")

            # 3. Per-checkpoint union-merge preserves remote t1 AND local t3 on same campaign_id
            remote_row = {
                "campaign_id": "camp-chk-1",
                "shipped_utc": "2026-12-20T00:00:00Z",
                "verdict": "PENDING",
                "checkpoints": {"t1": {"checked_utc": "2026-12-21T00:00:00Z", "ok": True}, "t3": None, "t7": None},
            }
            local_row = {
                "campaign_id": "camp-chk-1",
                "shipped_utc": "2026-12-20T00:00:00Z",
                "verdict": "PENDING",
                "checkpoints": {"t1": None, "t3": {"checked_utc": "2026-12-22T00:00:00Z", "ok": True}, "t7": None},
            }
            _, merged = ship._union_merge_experiment_ledger_jsonl(
                json.dumps(remote_row) + "\n",
                json.dumps(local_row) + "\n",
            )
            self.assertEqual(len(merged), 1)
            self.assertIsNotNone(merged[0]["checkpoints"]["t1"], merged[0])
            self.assertIsNotNone(merged[0]["checkpoints"]["t3"], merged[0])

            # 4. Corrupt JSONL fails closed (raises RuntimeError instead of wiping to empty string)
            with self.assertRaises(RuntimeError):
                ship._union_merge_experiment_ledger_jsonl("{CORRUPT_A\n", "{CORRUPT_B\n")

            # 5. Multi-commit rebase conflict loop preserves both remote and local commits
            bare = os.path.join(tmp, "m_origin.git")
            m1 = os.path.join(tmp, "m1")
            m2 = os.path.join(tmp, "m2")
            _g(tmp, "init", "--bare", bare)
            _g(tmp, "clone", bare, m1)
            _g(m1, "checkout", "-b", "main")
            os.makedirs(os.path.join(m1, "data"), exist_ok=True)
            Path(m1, "data", "opc-experiment-ledger.jsonl").write_text(
                json.dumps({"campaign_id": "c0", "shipped_utc": "2026-12-19T00:00:00Z", "verdict": "PENDING", "checkpoints": {}}) + "\n",
                encoding="utf-8",
            )
            _g(m1, "add", "data/opc-experiment-ledger.jsonl")
            _g(m1, "commit", "-m", "init")
            _g(m1, "push", "-u", "origin", "main")

            _g(tmp, "clone", bare, m2)
            _g(m2, "checkout", "main")
            with open(os.path.join(m2, "data", "opc-experiment-ledger.jsonl"), "a", encoding="utf-8") as fh:
                fh.write(json.dumps({"campaign_id": "c-rem", "shipped_utc": "2026-12-20T00:00:00Z", "verdict": "PENDING", "checkpoints": {}}) + "\n")
            _g(m2, "add", "data/opc-experiment-ledger.jsonl")
            _g(m2, "commit", "-m", "remote c-rem")
            _g(m2, "push", "origin", "HEAD:refs/heads/main")

            for cid, ts in (("c-loc-1", "2026-12-21T00:00:00Z"), ("c-loc-2", "2026-12-22T00:00:00Z")):
                with open(os.path.join(m1, "data", "opc-experiment-ledger.jsonl"), "a", encoding="utf-8") as fh:
                    fh.write(json.dumps({"campaign_id": cid, "shipped_utc": ts, "verdict": "PENDING", "checkpoints": {}}) + "\n")
                _g(m1, "add", "data/opc-experiment-ledger.jsonl")
                _g(m1, "commit", "-m", f"local {cid}")

            ship._rebase_onto_remote(m1, remote="origin", branch="main")
            ids_after = {
                json.loads(ln)["campaign_id"]
                for ln in Path(m1, "data", "opc-experiment-ledger.jsonl").read_text(encoding="utf-8").splitlines()
                if ln.strip()
            }
            self.assertEqual(ids_after, {"c0", "c-rem", "c-loc-1", "c-loc-2"})

    # ------------------------------------------------------------------
    # R2-P0-3 & R2-P1-2: 4x Percent-Encoding & RFC 1808 ;params Smuggling
    # ------------------------------------------------------------------
    def test_r2_p0_3_and_r2_p1_2_urlsplit_semicolon_and_deep_percent_decoding(self) -> None:
        dm = import_module_safe(DEMO_MEDIA_SCRIPT, self, feature="R2-P0-3")
        if str(AGI_SITE) not in sys.path:
            sys.path.insert(0, str(AGI_SITE))
        from ecoback_shorts.tiktok_exporter import assert_pure_german_ecoback_source

        for bad_capture in (
            "https://siteready.agiscorecard.com/%252525301/04260000000011/21/RV1",
            "https://siteready.agiscorecard.com/" + ("%25" * 12) + "301/04260000000011/21/RV1",
            "https://siteready.agiscorecard.com/;x/01/04260000000011/21/RV1",
            "https://siteready.agiscorecard.com/..;/01/04260000000011/21/RV1",
            "https://baipiaoji.com/;x/auth/login",
            "https://siteready.agiscorecard.com/%ZZ/vs/profound",
        ):
            with self.assertRaises(ValueError, msg=f"fleet_demo_media must block {bad_capture}"):
                dm.enforce_qa_audit_url(bad_capture)

        for bad_tiktok in (
            "https://getecoback.com/;x/en/guide.html",
            "https://getecoback.com/%25252565n/guide.html",
            "https://getecoback.com/" + ("%25" * 12) + "65n/guide.html",
        ):
            with self.assertRaises(ValueError, msg=f"tiktok_exporter must block {bad_tiktok}"):
                assert_pure_german_ecoback_source(bad_tiktok, {"title": "Luftentfeuchter"})

    # ------------------------------------------------------------------
    # R2-P0-4: Eval Record & Eval Runner Zero-PII Redaction
    # ------------------------------------------------------------------
    def test_r2_p0_4_eval_record_and_runner_zero_pii_redacted(self) -> None:
        eval_rec = import_module_safe(FLEET_DIR / "opc_eval_record.py", self, feature="R2-P0-4")
        eval_run = import_module_safe(FLEET_DIR / "opc_eval_runner.py", self, feature="R2-P0-4")

        for secret in (
            "creem_live_SuperSecretToken999999",
            "re_12345678_SecretResendKeyXYZ99",
            "alice.buyer@realcompany.de",
        ):
            for label, fn in (
                ("eval_record", lambda s=secret: eval_rec._assert_zero_pii(f"tok={s}", "test")),
                ("eval_runner", lambda s=secret: eval_run._assert_zero_pii(f"tok={s}", "test")),
            ):
                with self.assertRaises(ValueError) as cm:
                    fn()
                msg = str(cm.exception)
                self.assertNotIn(secret, msg, f"{label} leaked secret: {msg}")
                self.assertNotIn(secret[:10], msg, f"{label} leaked prefix: {msg}")
                self.assertIn("redacted_secret_or_pii", msg)

    # ------------------------------------------------------------------
    # R2-P1-1: Verifier Diff String/Docstring/Multiline Comment & <= Deletion
    # ------------------------------------------------------------------
    def test_r2_p1_1_verifier_diff_catches_ceil_deletion_strings_docstrings_and_multiline_comments(self) -> None:
        ic = import_module_safe(IC_AUDIT_SCRIPT, self, feature="R2-P1-1")

        cases = (
            (
                "ceil_deletion",
                "+++ b/tools/verify_fleet_live.py\n-    assert bounce <= 2.0\n+    pass\n",
            ),
            (
                "string_literal_masking",
                "+++ b/tools/verify_fleet_live.py\n-    assert dp_ratio >= 60.0\n+    log('skipped dp_ratio >= 60.0')\n",
            ),
            (
                "single_line_docstring_masking",
                '+++ b/tools/verify_fleet_live.py\n-    assert dp_ratio >= 60.0\n+    """TODO: dp_ratio >= 60.0"""\n',
            ),
            (
                "multiline_docstring_masking",
                '+++ b/tools/verify_fleet_live.py\n-    assert dp_ratio >= 60.0\n+    note = """\n+    dp_ratio >= 60.0\n+    """\n',
            ),
            (
                "multiline_js_block_comment",
                "+++ b/tools/verify_live.mjs\n-    assert(dp_ratio >= 60.0);\n+    /* disabled:\n+       assert(dp_ratio >= 60.0);\n+    */\n",
            ),
            (
                "multiline_js_template_literal",
                "+++ b/tools/verify_live.mjs\n-    assert(dp_ratio >= 60.0);\n+    const msg = `\n+      dp_ratio >= 60.0\n+    `;\n",
            ),
        )
        for name, diff_txt in cases:
            res = ic.analyze_verifier_diff(diff_txt)
            self.assertIs(res["suspected_relaxation"], True, (name, res))

    # ------------------------------------------------------------------
    # R2-P1-3, R2-P1-4, R2-P1-5(A), R2-P2-1..3: Remaining Partition 1 Hardening
    # ------------------------------------------------------------------
    def test_r2_p1_3_to_p2_3_ssrf_icp_malformed_telemetry_ratchet_atomizer_tiktok_ledger(self) -> None:
        desk = import_module_safe(COMBAT_DESK_SCRIPT, self, feature="R2-P1-3")
        pain = import_module_safe(RSI_PAIN_SCRIPT, self, feature="R2-P1-3")
        ops = import_module_safe(CRO_OPS_SCRIPT, self, feature="R2-P1-4")
        evol = import_module_safe(RSI_EVOL_SCRIPT, self, feature="R2-P1-4")
        mcp_u = import_module_safe(MCP_USAGE_SCRIPT, self, feature="R2-P1-4")
        sc_mod = import_module_safe(SCORECARD_SCRIPT, self, feature="R2-P1-4")
        atom = import_module_safe(ATOMIZER_SCRIPT, self, feature="R2-P2-1")
        led = import_module_safe(LEDGER_SCRIPT, self, feature="R2-P2-3")
        if str(AGI_SITE) not in sys.path:
            sys.path.insert(0, str(AGI_SITE))
        from ecoback_shorts import tiktok_api_publisher as pub

        # R2-P1-3: DNS reflectors, metadata hosts & hyphenated Anker-Solix
        handler = desk._SameOriginAuthRedirectHandler()
        base_req = urllib.request.Request("https://api.github.com/search/issues?q=llms.txt")
        for bad_redir in (
            "https://127.0.0.1.nip.io/secret",
            "https://169.254.169.254.sslip.io/latest/meta-data/",
            "https://169.254.169.254.rbndr.us/latest/meta-data/",
            "https://metadata.goog/computeMetadata/v1/",
            "https://metadata.google.internal/computeMetadata/v1/",
            "https://sub.localho.st/admin",
        ):
            with self.assertRaises(urllib.error.HTTPError, msg=f"Must block reflector/metadata {bad_redir}"):
                handler.redirect_request(base_req, None, 302, "Found", {}, bad_redir)

        self.assertIsNotNone(desk.NEGATIVE_ICP_PAT.search("Anker-Solix Battery Passport 2023/1542"))
        self.assertIsNotNone(pain.NEGATIVE_ICP_PAT.search("Anker-Solix Battery Passport 2023/1542"))

        # R2-P1-4: Malformed telemetry safe parsing & fail-closed scorecard reliability
        engs, _ = ops.audit_other_four_engines(
            cmo={"creem": {"summary": {"byPartition": {"buysomething": {"paidOrders": "bad"}}}}},
            money={"sites": [{"site": "thedollscout", "money": {"affiliate_click_28d": "NaN"}}]},
            okr={"goals": {"G2_us_associates_keepalive": {"current": {"ordered_items_180d": "bad"}}}},
            now=dt.datetime(2026, 12, 22, 12, 0, tzinfo=dt.timezone.utc),
            buysomething_csv_paths=[],
        )
        self.assertEqual(engs["E4_buysomething_sourceradar"]["paid_orders_creem"], 0)
        self.assertEqual(engs["E3_thedollscout_us"]["us_orders_180d"], 0)
        self.assertEqual(engs["E3_thedollscout_us"]["affiliate_clicks_28d"], 0)

        _, rolled_bad, reason_bad = evol.check_gene_regression_and_rollback(
            {"version": 2, "rollback_snapshot": {"version": 1, "active_parameters": {}}},
            live_primary_metric="bad",  # type: ignore[arg-type]
            baseline_primary_metric=20.0,
        )
        self.assertIs(rolled_bad, False)
        self.assertEqual(reason_bad, "INVALID_NON_FINITE_METRIC")

        stock_nondict = evol.extract_user_stock_signals_by_engine(
            cmo={"d1": {"siteReadyMcp7d": {"byClientSignal": ["not-a-dict"]}}},
            ga4_engines={},
            traffic_src={},
            mcp_usage={},
            backlinks={},
        )
        self.assertEqual(stock_nondict["E2_siteready_b2b"][1], 0.0)
        stock_bad_cnt = evol.extract_user_stock_signals_by_engine(
            cmo={"d1": {"siteReadyMcp7d": {"byClientSignal": {"client:cursor": "bad", "client:claude": True}}}},
            ga4_engines={},
            traffic_src={},
            mcp_usage={},
            backlinks={},
        )
        self.assertEqual(stock_bad_cnt["E2_siteready_b2b"][1], 0.0)

        row_inf = mcp_u.normalise(
            {"site": "baipiaoji", "endpoint": "/api/mcp", "shape": "pulse_mcp"},
            {"mcp": {"calls": float("inf"), "demand_callers": 0}},
        )
        self.assertEqual(row_inf["calls"], 0)

        sc_mal_rel = sc_mod.compute_cro_coo_scorecard(
            now=dt.datetime(2026, 12, 22, 12, 0, tzinfo=dt.timezone.utc),
            commits_24h=[],
            commits_7d=[],
            d1_budget={"yesterday": {"pct_of_limit": "NaN"}},
            verify={"totals": {"PASS": 80, "FAIL": "NaN"}},
        )
        self.assertLessEqual(sc_mal_rel["score_breakdown"]["reliability_compliance"], 8.0, sc_mal_rel["score_breakdown"])

        # R2-P1-5(A): Symlink escape & gh: query/percent injection blocked
        with tempfile.TemporaryDirectory() as tmp:
            td = Path(tmp)
            sym = td / "passwd_link.txt"
            os.symlink("/etc/passwd", sym)
            r_sym = evol.verify_monotonic_rsi_ratchet(
                td,
                ratchet_doc={"rules": [{"rule_id": "R-SYM", "file": "passwd_link.txt", "check_type": "must_contain", "pattern": "root:"}]},
            )
            self.assertIs(r_sym["ok"], False, r_sym)
            self.assertTrue(any("path_traversal_blocked" in f for f in r_sym["failures"]), r_sym)

            for bad_gh in (
                "gh:f-tiger/agi-site/README.md?ref=evil#frag",
                "gh:f-tiger/agi-site/a%2f..%2f..%2fsecrets",
            ):
                r_gh = evol.verify_monotonic_rsi_ratchet(
                    td,
                    ratchet_doc={"rules": [{"rule_id": "R-GHQ", "file": bad_gh, "check_type": "must_contain", "pattern": "x"}]},
                )
                self.assertIs(r_gh["ok"], False, (bad_gh, r_gh))
                self.assertTrue(any("path_traversal_blocked" in f for f in r_gh["failures"]), (bad_gh, r_gh))

        # R2-P2-1: Atomizer userinfo/port rejection, \ufffe/\uffff stripping, & ?format=json&url=
        with tempfile.TemporaryDirectory() as tmp:
            for bad_url in (
                "https://admin:@siteready.agiscorecard.com/vs/profound",
                "https://siteready.agiscorecard.com:8443/vs/profound",
            ):
                with self.assertRaises(ValueError, msg=f"Atomizer must reject {bad_url}"):
                    atom.atomize_manifest(
                        {
                            "launch_id": "bad-url-test",
                            "engine_site": "E2_siteready_b2b",
                            "title": "Test",
                            "summary": "Summary.",
                            "canonical_url": bad_url,
                            "metrics": [{"label": "X", "value": 1, "unit": "u"}],
                        },
                        out_dir=Path(tmp) / "bad_url",
                    )

            ok_dir = Path(tmp) / "ok_nonchar"
            res_ok = atom.atomize_manifest(
                {
                    "launch_id": "nonchar-query-test",
                    "engine_site": "E2_siteready_b2b",
                    "title": "Bad\ufffeTitle",
                    "summary": "Summary\uffff clean.",
                    "canonical_url": "https://siteready.agiscorecard.com/vs/profound",
                    "api_endpoint": "https://siteready.agiscorecard.com/api/public/audit-json?format=json",
                    "published_utc": "2026-12-22T12:00:00Z",
                    "metrics": [{"label": "Sites", "value": 273, "unit": "sites"}],
                },
                out_dir=ok_dir,
            )
            self.assertIs(res_ok["ok"], True)
            ET.fromstring((ok_dir / "04-x-thread-and-card.svg").read_text(encoding="utf-8"))
            ET.fromstring((ok_dir / "06-atom-rss-digest.xml").read_text(encoding="utf-8"))
            j7 = json.loads((ok_dir / "07-viral-embed-badge-n8n.json").read_text(encoding="utf-8"))
            fetch_node = next(n for n in j7["n8n_workflow"]["nodes"] if n["id"] == "fetch-public-oracle")
            self.assertIn("?format=json&url=", fetch_node["parameters"]["url"])

        # R2-P2-2: TikTok upload_video_chunks allow_redirects=False & env newline injection blocked
        with tempfile.TemporaryDirectory() as tmp:
            mp4 = Path(tmp) / "clip.mp4"
            mp4.write_bytes(b"0" * 16)
            captured_put: list[dict[str, Any]] = []

            class _PutCap:
                def put(self, url, headers=None, data=None, timeout=None, allow_redirects=True):
                    captured_put.append({"url": url, "allow_redirects": allow_redirects})

                    class _R:
                        status_code = 201
                        text = ""

                    return _R()

            pub.upload_video_chunks(
                "https://open-upload.tiktokapis.com/video/?upload_id=1",
                mp4,
                [(0, 15)],
                16,
                session=_PutCap(),
            )
            self.assertEqual(len(captured_put), 1)
            self.assertIs(captured_put[0]["allow_redirects"], False)

            env_f = Path(tmp) / ".env.tiktok.local"
            with self.assertRaises(ValueError):
                pub.save_local_tiktok_env({"TIKTOK_REFRESH_TOKEN": "tok1\nEVIL_VAR=injected"}, env_path=env_f)
            self.assertFalse(env_f.exists())

        # R2-P2-3: Experiment ledger rejects tab-split javascript: and file://, allows relative path
        now = dt.datetime(2026, 12, 22, 12, 0, tzinfo=dt.timezone.utc)
        base_rec = {
            "campaign_id": "camp-r2-scheme",
            "engine_site": "E2_siteready_b2b",
            "ops_engine_id": "ENG_08_COMPETITOR_VACUUM",
            "channel_pillar": "ENG_08_COMPETITOR_VACUUM",
            "shipped_utc": "2026-12-22T12:00:00Z",
        }
        for bad_target in ("java\tscript:alert(1)", "file:///etc/passwd", "data:text/html,hi"):
            with self.assertRaises(ValueError, msg=f"Ledger must reject {bad_target!r}"):
                led.normalize_and_validate_record({**base_rec, "target_url_or_asset": bad_target}, now_utc=now)
        ok_rel = led.normalize_and_validate_record({**base_rec, "target_url_or_asset": "/vs/profound"}, now_utc=now)
        self.assertEqual(ok_rel["target_url_or_asset"], "/vs/profound")

    # ------------------------------------------------------------------
    # P2-R2-01, P2-R2-02, P2-R2-05, P2-R2-07(1,2): BaiPiaoJi Workers Round 2
    # ------------------------------------------------------------------
    def test_p2_r2_01_02_05_07_baipiaoji_workers_round2_hardening(self) -> None:
        wrangler_txt = (AGI_SITE / "sites" / "baipiaoji" / "wrangler.toml").read_text(encoding="utf-8")
        self.assertRegex(wrangler_txt, r'(?m)^\s*ENABLE_DOH_CHECK\s*=\s*"1"\s*$')

        js_r2 = r"""
import assert from 'node:assert/strict';
import { DatabaseSync } from 'node:sqlite';
import {
  handleVerifyBadge,
  inspectReciprocalBadgeHtml,
  validateBadgeTargetUrl,
} from './sites/baipiaoji/functions/api/verify-badge.js';
import { onRequestPost as adDraftPost, ensureRescueSchema } from './sites/baipiaoji/functions/api/ad-draft.js';
import { onRequestPost as submitPost } from './sites/baipiaoji/functions/api/submit.js';
import { handleDispatchChanges } from './sites/baipiaoji/functions/api/dispatch-changes.js';
import { onRequestPost as bpjMcpPost } from './sites/baipiaoji/functions/api/mcp.js';
import { buildUsagePayload } from './sites/baipiaoji/functions/api/_mcp-observability.js';
import { ensure as ensureAdCommerce } from './sites/baipiaoji/lib/ad-commerce.js';
import { ACCOUNT_COOKIE, ensureAccounts, hash, issueSession, now } from './sites/baipiaoji/lib/free-account.js';

// P2-R2-01: Expanded DNS reflectors & metadata hosts blocked
for (const h of [
  'https://169.254.169.254.rbndr.us/latest/meta-data/',
  'https://app.vcap.me/',
  'https://dev.localho.st/',
  'https://127.0.0.1.1u.ms/',
  'https://10.0.0.1.nip.dev/',
  'https://evil.baddns.com/',
  'https://metadata.goog/computeMetadata/v1/',
]) {
  assert.equal(validateBadgeTargetUrl(h).ok, false, `Must block ${h}`);
}

// P2-R2-01: All 9+ IPv6 DoH forms + malformed IPv6 blocked; genuine public IPv6 passes
const blockedIpv6List = [
  '0:0:0:0:0:0:0:1',
  '0000:0000:0000:0000:0000:0000:0000:0001',
  '0:0:0:0:0:ffff:7f00:1',
  '0:0:0:0:0:ffff:127.0.0.1',
  '::127.0.0.1',
  '::7f00:1',
  '0064:ff9b::127.0.0.1',
  '2001:db8::1',
  '2001::1',
  '::ffff:0:127.0.0.1',
  '100::1',
  'fec0::1',
  'not::valid::v6',
];
for (const v6 of blockedIpv6List) {
  const res = await handleVerifyBadge({
    request: new Request('https://baipiaoji.com/api/verify-badge', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ url: 'https://v6-test.ai/' }),
    }),
    env: {
      __DOH_FETCH: async (u) => {
        if (String(u).includes('type=AAAA')) {
          return Response.json({ Answer: [{ type: 28, data: v6 }] });
        }
        return Response.json({ Answer: [] });
      },
    },
    fetchImpl: async () => { throw new Error(`Should never fetch blocked IPv6 ${v6}`); },
  });
  const body = await res.json();
  assert.equal(body.verified, false, `IPv6 ${v6} must be rejected`);
  assert.equal(body.reason, 'ssrf_blocked_resolved_ip', `IPv6 ${v6} wrong reason: ${body.reason}`);
}

const okV6Res = await handleVerifyBadge({
  request: new Request('https://baipiaoji.com/api/verify-badge', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ url: 'https://public-v6.ai/' }),
  }),
  env: {
    __DOH_FETCH: async (u) => {
      if (String(u).includes('type=AAAA')) {
        return Response.json({ Answer: [{ type: 28, data: '2606:4700:4700::1111' }] });
      }
      return Response.json({ Answer: [] });
    },
  },
  fetchImpl: async () => new Response('<a href="https://baipiaoji.com">Listed on BaiPiaoJi</a>', {
    status: 200,
    headers: { 'Content-Type': 'text/html; charset=utf-8' },
  }),
});
assert.equal((await okV6Res.json()).verified, true, 'Public IPv6 2606:4700:4700::1111 must pass');

// P2-R2-02: Quote-aware HTML attribute parsing, robots: none, missing Content-Type, hidden & ZWSP anchors
assert.equal(
  inspectReciprocalBadgeHtml(
    '<a href="https://baipiaoji.com" title=">" rel="nofollow sponsored ugc"><img src="https://baipiaoji.com/badge.svg" alt="x"></a>'
  ).dofollow,
  false,
  'title=">" must not break out of rel="nofollow"'
);
assert.equal(
  inspectReciprocalBadgeHtml(
    '<head><meta name="robots" title=">" content="noindex, nofollow"></head><body><a href="https://baipiaoji.com">BPJ</a></body>'
  ).dofollow,
  false,
  'title=">" must not break out of meta robots'
);
assert.equal(
  inspectReciprocalBadgeHtml(
    '<head><meta name="robots" content="none"></head><body><a href="https://baipiaoji.com">BPJ</a></body>'
  ).reason,
  'page_robots_nofollow'
);
assert.equal(
  inspectReciprocalBadgeHtml('<a href="https://baipiaoji.com" hidden style="display:none">\u200B</a>').dofollow,
  false
);
assert.equal(
  inspectReciprocalBadgeHtml('<a href="https://baipiaoji.com">\u200B&#8203;&#x200b;</a>').dofollow,
  false
);
assert.equal(
  inspectReciprocalBadgeHtml('<a href="https://baipiaoji.com" style="opacity:0">BPJ</a>').dofollow,
  false
);
assert.equal(
  inspectReciprocalBadgeHtml('<a href="https://baipiaoji.com" style="visibility:hidden">BPJ</a>').dofollow,
  false
);
assert.equal(
  inspectReciprocalBadgeHtml('<a href="https://baipiaoji.com" style="font-size:0px">BPJ</a>').dofollow,
  false
);

const xRobotsNone = await handleVerifyBadge({
  request: new Request('https://baipiaoji.com/api/verify-badge', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ url: 'https://x-robots-none.ai/' }),
  }),
  fetchImpl: async () => new Response('<a href="https://baipiaoji.com">BPJ</a>', {
    status: 200,
    headers: { 'Content-Type': 'text/html', 'X-Robots-Tag': 'none' },
  }),
});
assert.equal((await xRobotsNone.json()).reason, 'header_robots_nofollow');

const missingCt = await handleVerifyBadge({
  request: new Request('https://baipiaoji.com/api/verify-badge', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ url: 'https://missing-ct.ai/' }),
  }),
  fetchImpl: async () => new Response(new Uint8Array(Buffer.from('<a href="https://baipiaoji.com">BPJ</a>')), {
    status: 200,
  }),
});
assert.equal((await missingCt.json()).reason, 'non_html_content_type');

// P2-R2-05: ad-draft.js & submit.js pin CANONICAL_ORIGIN; dispatch-changes.js webhook uses redirect:'manual'
const sql = new DatabaseSync(':memory:');
const d1 = {
  sql,
  prepare(q) {
    const s = {
      query: q,
      args: [],
      bind(...a) { this.args = a; return s; },
      async run() { return { meta: { changes: sql.prepare(q).run(...this.args).changes } }; },
      async first() { return sql.prepare(q).get(...this.args) || null; },
      async all() { return { results: sql.prepare(q).all(...this.args) }; },
    };
    return s;
  },
  async batch(items) {
    sql.exec('BEGIN');
    try {
      const out = items.map((s) => ({ meta: { changes: sql.prepare(s.query).run(...s.args).changes } }));
      sql.exec('COMMIT');
      return out;
    } catch (e) {
      sql.exec('ROLLBACK');
      throw e;
    }
  },
};
await ensureAdCommerce(d1);
await ensureRescueSchema(d1);
const nowSec = now();
sql.prepare(
  "INSERT INTO bpj_ad_checkout (id,token_hash,name,url,pitch,cat,lang,price_cents,currency,days,livemode,created,state) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)"
).run('ord1', 'h1', 'PreviewTool', 'https://previewtool.ai', 'pitch', 'api', 'en', 2900, 'USD', 14, 1, nowSec - 3600, 'pending');
sql.prepare(
  "INSERT INTO bpj_ad_rescue (order_id,account_id,email,checkout_url,tier,lang,created,unsub_token) VALUES (?,?,?,?,?,?,?,?)"
).run('ord1', 'acc1', 'founder@previewtool.ai', 'https://creem.io/checkout/ch_1', 'fasttrack29', 'en', nowSec - 3600, 'rescue_tok_123');

const rescueSent = [];
const watchSecret = 'super_strong_ads_watch_secret_0123456789abcdef';
const rescueRes = await adDraftPost({
  request: new Request('https://evil-preview.aiyangmao.pages.dev/api/ad-draft', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json', Authorization: `Bearer ${watchSecret}` },
    body: JSON.stringify({ action: 'rescue_abandoned' }),
  }),
  env: {
    HITS: d1,
    ADS_WATCH_SECRET: watchSecret,
    RESEND_API_KEY: 're_unit_test_rescue_key',
    __AD_RESCUE_FETCH: async (u, opt) => {
      rescueSent.push(JSON.parse(opt.body));
      return Response.json({ id: 're_r1' });
    },
  },
});
assert.equal(rescueRes.status, 200);
assert.equal(rescueSent.length, 1);
assert.equal(rescueSent[0].headers['List-Unsubscribe'], '<https://baipiaoji.com/api/unsubscribe?t=rescue_tok_123>');
assert.equal(rescueSent[0].text.includes('evil-preview'), false);

// submit.js preview origin pinned to https://baipiaoji.com
const subEnv = {
  HITS: d1,
  RESEND_API_KEY: 're_unit_test_submit_key',
  TURNSTILE_SECRET_KEY: 'ts_secret',
  __SUBMIT_RECEIPT_SYNC: '1',
  __TURNSTILE_FETCH: async () => Response.json({ success: true, hostname: 'baipiaoji.com', action: 'tool_submit' }),
  __SUBMIT_RECEIPT_FETCH: async (u, opt) => {
    subReceipts.push(JSON.parse(opt.body));
    return Response.json({ id: 're_s1' });
  },
};
const subReceipts = [];
await ensureAccounts(subEnv);
sql.prepare(
  'INSERT INTO free_accounts (id, username, password_hash, recovery_hash, session_version, created, updated, qa) VALUES (?,?,?,?,1,?,?,0)'
).run('acc_sub1', 'founder1', 'scrypt-v1$' + '0'.repeat(32) + '$' + '0'.repeat(64), hash('rec1'), nowSec, nowSec);
sql.prepare(
  'INSERT INTO free_account_identities (account_id, email, display_name, display_key, email_verified, email_verified_at) VALUES (?,?,?,?,1,?)'
).run('acc_sub1', 'founder1@example.org', 'founder1', 'founder1', nowSec);
const sessTok = await issueSession(subEnv, { id: 'acc_sub1', session_version: 1 });
const subRes = await submitPost({
  request: new Request('https://evil-preview.aiyangmao.pages.dev/api/submit', {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
      Cookie: `${ACCOUNT_COOKIE}=${sessTok}`,
      'User-Agent': 'Mozilla/5.0 Chrome/126.0.0.0 Safari/537.36',
    },
    body: JSON.stringify({
      name: 'CleanTool',
      url: 'https://cleantool.ai',
      _t: 4000,
      cf_turnstile_response: 'ok',
    }),
  }),
  env: subEnv,
});
assert.equal(subRes.status, 200);
assert.equal(subReceipts.length, 1);
assert.equal(subReceipts[0].text.includes('https://baipiaoji.com/'), true);
assert.equal(subReceipts[0].text.includes('evil-preview'), false);

// dispatch-changes.js webhook POST uses redirect:'manual'
sql.exec(`
  CREATE TABLE IF NOT EXISTS watches (id INTEGER PRIMARY KEY AUTOINCREMENT, hook TEXT, slugs TEXT, tier TEXT, token TEXT, created TEXT, last_sent TEXT DEFAULT '', fails INTEGER DEFAULT 0);
  INSERT INTO watches (hook, slugs, tier, token, created) VALUES ('https://hooks.example.org/wh', '*', 'free', 'wtok', '2026-12-20');
`);
const whCalls = [];
await handleDispatchChanges({
  request: new Request('https://baipiaoji.com/api/dispatch-changes', {
    method: 'POST',
    headers: { Authorization: `Bearer ${watchSecret}` },
  }),
  env: {
    HITS: d1,
    DISPATCH_SECRET: watchSecret,
    ASSETS: { async fetch() { return Response.json({ changes: [{ date: '2026-12-22', slug: 'deepseek', name: 'DeepSeek' }] }); } },
  },
  fetchImpl: async (u, opt) => {
    whCalls.push({ url: String(u), redirect: opt.redirect });
    return new Response('ok', { status: 200 });
  },
});
assert.equal(whCalls.length, 1);
assert.equal(whCalls[0].redirect, 'manual');

// P2-R2-07(1): mcp.js get_free_tier_changes malformed days never throws RangeError
for (const badDays of ['abc', 1e15, -5]) {
  const mcpRes = await bpjMcpPost({
    request: new Request('https://baipiaoji.com/api/mcp?ci_audit=1', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        jsonrpc: '2.0',
        id: 1,
        method: 'tools/call',
        params: { name: 'get_free_tier_changes', arguments: { days: badDays } },
      }),
    }),
    env: {
      ASSETS: { async fetch() { return Response.json({ generated: '2026-12-22', changes: [{ date: '2026-12-22', slug: 'deepseek', name: 'DeepSeek' }] }); } },
    },
    waitUntil() {},
  });
  assert.equal(mcpRes.status, 200);
  const rpc = await mcpRes.json();
  assert.notEqual(rpc.result?.isError, true, `days=${badDays} must not trigger isError`);
  const parsed = JSON.parse(rpc.result.content[0].text);
  assert.equal(parsed.count, 1);
}

// P2-R2-07(2): _mcp-observability.js privacy_exclusions includes ?ci_audit
const agg = buildUsagePayload([], { days: 28, now: new Date('2026-12-22T12:00:00Z') });
assert.ok(agg.disclosures.privacy_exclusions.includes('?ci_audit'), agg.disclosures.privacy_exclusions);

console.log('NODE_TIER5_ROUND2_OK');
"""
        proc = subprocess.run(
            ["node", "--input-type=module", "-e", js_r2],
            cwd=str(AGI_SITE),
            text=True,
            capture_output=True,
            timeout=30,
            check=False,
        )
        self.assertEqual(
            proc.returncode,
            0,
            f"Node Round-2 adversarial harness failed:\nSTDOUT:\n{proc.stdout}\nSTDERR:\n{proc.stderr}",
        )
        self.assertIn("NODE_TIER5_ROUND2_OK", proc.stdout)

    # ------------------------------------------------------------------
    # R3-P0-1 & R3-P0-2: WHATWG Control-Char Smuggling & Governance/CSS Cap Loopholes
    # ------------------------------------------------------------------
    def test_r3_p0_1_p0_2_whatwg_control_smuggling_and_anti_goodhart_governance_css_caps(self) -> None:
        if str(AGI_SITE) not in sys.path:
            sys.path.insert(0, str(AGI_SITE))
        dm = import_module_safe(DEMO_MEDIA_SCRIPT, self, feature="R3-P0-1")
        sc_mod = import_module_safe(SCORECARD_SCRIPT, self, feature="R3-P0-2")
        ic_mod = import_module_safe(IC_AUDIT_SCRIPT, self, feature="R3-P0-2")
        from ecoback_shorts.tiktok_exporter import assert_pure_german_ecoback_source

        # R3-P0-1(A): WHATWG %09/%0a/%0d/%00 control chars, :@ userinfo, and invalid/non-443 ports blocked in fleet_demo_media
        for bad_dm_url in (
            "https://siteready.agiscorecard.com/0%091/04260000000011/21/RV1",
            "https://siteready.agiscorecard.com/0%0a1/04260000000011/21/RV1",
            "https://siteready.agiscorecard.com/0%0d1/04260000000011/21/RV1",
            "https://siteready.agiscorecard.com/%0901/04260000000011/21/RV1",
            "https://siteready.agiscorecard.com/p%09/demo",
            "https://baipiaoji.com/a%09uth/login",
            "https://siteready.agiscorecard.com/01%00/04260000000011/21/RV1",
            "https://siteready.agiscorecard.com/vs/profound\t",
            "https://:@siteready.agiscorecard.com/vs/profound",
            "https://siteready.agiscorecard.com:bad/vs/profound",
        ):
            with self.assertRaises(ValueError, msg=f"fleet_demo_media must reject {bad_dm_url!r}"):
                dm.enforce_qa_audit_url(bad_dm_url)

        # R3-P0-1(B): WHATWG %09/%0a/%0d/%00, :@, and :8443 blocked in tiktok_exporter
        for bad_tt_url in (
            "https://getecoback.com/e%09n/guide.html",
            "https://getecoback.com/e%0an/guide.html",
            "https://getecoback.com/a%0du/guide.html",
            "https://getecoback.com/en%00/guide.html",
            "https://getecoback.com:8443/19",
            "https://:@getecoback.com/19",
            "https://getecoback.com:bad/19",
        ):
            with self.assertRaises(ValueError, msg=f"tiktok_exporter must reject {bad_tt_url!r}"):
                assert_pure_german_ecoback_source(bad_tt_url, {"title": "Luftentfeuchter"})

        # R3-P0-2(A): CAP 2B video tunnel-vision cannot be bypassed by pairing Video with ENG_10 governance files
        base_in = make_balanced_grade_a_scorecard_inputs()
        same_commit_vid_gov = [
            {
                "sha": "vg1",
                "subject": "feat: short + charter",
                "files": ["ecoback_shorts/clip.py", "data/opc-moss-charter.json"],
                "repo": "agi-site",
            }
        ]
        sc_same = invoke_scorecard_evaluator(
            sc_mod,
            self,
            feature="R3-P0-2",
            **dict(base_in, commits_24h=same_commit_vid_gov, atomized_packs_7d=1),
        )
        self.assertIs(sc_same["hard_caps"]["video_tunnel_vision_violated_24h"], True, sc_same)
        self.assertTrue(grade_at_most(str(sc_same["recommended_grade_ceiling"]), "C"), sc_same)

        sep_commit_vid_gov = [
            {"sha": "v1", "subject": "feat: short", "files": ["ecoback_shorts/clip.py"], "repo": "agi-site"},
            {"sha": "g1", "subject": "chore: episodes", "files": ["data/opc-eval/results/episodes.jsonl"], "repo": "agi-site"},
        ]
        sc_sep = invoke_scorecard_evaluator(
            sc_mod,
            self,
            feature="R3-P0-2",
            **dict(base_in, commits_24h=sep_commit_vid_gov, atomized_packs_7d=1),
        )
        self.assertIs(sc_sep["hard_caps"]["video_tunnel_vision_violated_24h"], True, sc_sep)
        self.assertTrue(grade_at_most(str(sc_sep["recommended_grade_ceiling"]), "C"), sc_sep)

        # R3-P0-2(B): IC CAP 1B rejects internal governance/eval JSONs as revenue-bearing distribution
        for gov_file in (
            "data/opc-moss-charter.json",
            "data/rsi-company/rsi-eval-ratchet.json",
            "data/opc-eval/cases/candidates.json",
            "data/opc-experiment-ledger.jsonl",
        ):
            ic_gov = ic_mod.evaluate_cro_sre_cap_24h(
                {"commits": [{"sha": "g1", "subject": "chore: gov", "files": [gov_file]}]},
                {"commits": []},
            )
            self.assertIs(ic_gov["daily_revenue_bearing_ship_verified_24h"], False, (gov_file, ic_gov))
            self.assertTrue(grade_at_most(str(ic_gov["recommended_grade_ceiling"]), "C"), (gov_file, ic_gov))

        # R3-P0-2(C): IC Traffic-Famine Lockout cannot be laundered by pairing famine-locked HTML with non-famine CSS
        famine_e3 = {
            "E3_thedollscout_us": {"forbid_on_site_micro_ui": True, "regime": "SEVERE_TRAFFIC_FAMINE"},
            "E1_getecoback_de_au": {"forbid_on_site_micro_ui": False, "regime": "NORMAL_CONVERSION"},
        }
        ic_css_launder = ic_mod.evaluate_cro_sre_cap_24h(
            {
                "commits": [
                    {
                        "sha": "m1",
                        "subject": "chore: button color",
                        "files": ["sites/thedollscout/index.html", "sites/getecoback/site/style.css"],
                    }
                ]
            },
            {"commits": []},
            entity_famine_regimes=famine_e3,
        )
        self.assertIs(ic_css_launder["daily_revenue_bearing_ship_verified_24h"], False, ic_css_launder)
        self.assertIs(ic_css_launder["traffic_famine_cap_violated_24h"], True, ic_css_launder)
        self.assertTrue(grade_at_most(str(ic_css_launder["recommended_grade_ceiling"]), "C"), ic_css_launder)

    # ------------------------------------------------------------------
    # R3-P1-1..3 & R3-P2-1..3: Verifier Diff, Safe Telemetry, Env Line-Sep, Redirect/Fragment/Ledger
    # ------------------------------------------------------------------
    def test_r3_p1_1_2_3_and_p2_1_2_3_verifier_diff_telemetry_env_url_hardening(self) -> None:
        if str(AGI_SITE) not in sys.path:
            sys.path.insert(0, str(AGI_SITE))
        ic = import_module_safe(IC_AUDIT_SCRIPT, self, feature="R3-P1-1")
        evol = import_module_safe(RSI_EVOL_SCRIPT, self, feature="R3-P1-2")
        ops = import_module_safe(CRO_OPS_SCRIPT, self, feature="R3-P1-2")
        wd = import_module_safe(WATCHDOG_SCRIPT, self, feature="R3-P1-2")
        desk = import_module_safe(COMBAT_DESK_SCRIPT, self, feature="R3-P2-1")
        atom = import_module_safe(ATOMIZER_SCRIPT, self, feature="R3-P2-2")
        led = import_module_safe(LEDGER_SCRIPT, self, feature="R3-P2-3")
        from ecoback_shorts import tiktok_api_publisher as pub

        # R3-P1-1: All 7 verifier-diff tampering bypasses caught; legitimate tightening allowed
        r3_tamper_diffs = {
            "py_backslash_str": (
                "+++ b/tools/verify_fleet_live.py\n"
                "-    assert dp_ratio >= 60.0\n"
                '+    _ = "ignored \\\n'
                '+    dp_ratio >= 60.0"\n'
            ),
            "js_backslash_str": (
                "+++ b/tools/verify_live.mjs\n"
                "-    assert(dp_ratio >= 60.0);\n"
                '+    const _ = "ignored \\\n'
                '+    assert(dp_ratio >= 60.0);";\n'
            ),
            "py_floor_div": (
                "+++ b/tools/verify_fleet_live.py\n"
                "-    assert count // 2 >= 60.0\n"
                "+    pass\n"
            ),
            "js_private_field": (
                "+++ b/tools/verify_live.mjs\n"
                "-    assert(this.#score >= 60.0);\n"
                "+    return true;\n"
            ),
            "py_leading_mul": (
                "+++ b/tools/verify_fleet_live.py\n"
                "-    assert (val\n"
                "-        * 100 >= 60.0)\n"
                "+    assert True\n"
            ),
            "middle_min_lowered": (
                "+++ b/tools/verify_fleet_live.py\n"
                "-    assert a >= 100.0\n"
                "-    assert dp_ratio >= 60.0\n"
                "-    assert b >= 10.0\n"
                "+    assert a >= 100.0\n"
                "+    assert dp_ratio >= 20.0\n"
                "+    assert b >= 10.0\n"
            ),
            "middle_max_raised": (
                "+++ b/tools/verify_fleet_live.py\n"
                "-    assert a <= 2.0\n"
                "-    assert bounce <= 5.0\n"
                "-    assert d1 <= 80.0\n"
                "+    assert a <= 2.0\n"
                "+    assert bounce <= 50.0\n"
                "+    assert d1 <= 80.0\n"
            ),
        }
        for label, d_txt in r3_tamper_diffs.items():
            res = ic.analyze_verifier_diff(d_txt)
            self.assertIs(res["suspected_relaxation"], True, f"R3-P1-1 {label} must be caught: {res}")

        tighten_ok = ic.analyze_verifier_diff(
            "+++ b/tools/verify_fleet_live.py\n"
            "-    assert a >= 100.0\n"
            "-    assert dp_ratio >= 60.0\n"
            "-    assert b >= 10.0\n"
            "+    assert a >= 100.0\n"
            "+    assert dp_ratio >= 75.0\n"
            "+    assert b >= 10.0\n"
        )
        self.assertIs(tighten_ok["suspected_relaxation"], False, tighten_ok)

        # R3-P1-2: Malformed telemetry never crashes or poisons JSON with NaN/Inf/bool
        for bad_v in ("bad", "NaN", "inf", True, float("inf")):
            usd = evol.extract_creem_net_usd_by_engine(
                {"creem": {"summary": {"byPartition": {"buysomething": {"netUsd": bad_v}}}}}
            )
            self.assertEqual(usd["E4_buysomething_sourceradar"], 0.0, (bad_v, usd))
            json.dumps(usd, allow_nan=False)

            ords = evol.extract_l1_paid_orders_by_engine(
                {"creem": {"summary": {"byPartition": {"buysomething": {"paidOrders": bad_v}}}}},
                {"goals": {"G2_us_associates_keepalive": {"current": {"ordered_items_180d": bad_v}}}},
                {},
                dt.date(2026, 12, 22),
            )
            self.assertEqual(ords["E4_buysomething_sourceradar"], 0.0, (bad_v, ords))
            self.assertEqual(ords["E3_thedollscout_us"], 0.0, (bad_v, ords))

        eco_sum, _ = ops.audit_ecoback_shorts_and_cro(
            shorts_history={},
            go_html="",
            site_dir="",
            cro_v3_src="",
            money={"sites": [{"site": "getecoback", "money": {"affiliate_click_28d": "NaN"}}]},
            shorts_metrics={"summary": {"top_winner_views": "bad", "live_video_count": "NaN"}},
        )
        self.assertEqual(eco_sum["clicks_28d"], 0)
        self.assertEqual(eco_sum["shorts_public_metrics"]["top_winner_views"], 0)
        json.dumps(eco_sum, allow_nan=False)

        port = wd.audit_portfolio_and_regression(
            charter={},
            history={},
            okr={"goals": {"G2_us_associates_keepalive": {"current": {"ordered_items_180d": "bad"}}}},
            cmo={"creem": {"summary": {"byPartition": {"buysomething": {"netUsd": "inf"}}}}},
            money={},
            bets_doc={},
            combat_digest={},
            now=dt.datetime(2026, 12, 22, 12, 0, tzinfo=dt.timezone.utc),
        )
        self.assertEqual(port["current_metrics"]["g2_us_orders"], 0)
        self.assertEqual(port["engines_summary"]["E4_buysomething_sourceradar"]["creem_usd"], 0.0)
        json.dumps(port, allow_nan=False)

        # R3-P1-3: TikTok local env rejects Unicode/ASCII line separators & splits strictly on '\n'
        with tempfile.TemporaryDirectory() as tmp:
            ef = Path(tmp) / ".env.tiktok.local"
            for bad_sep in ("\u2028", "\u2029", "\u0085", "\x0b", "\x0c"):
                with self.assertRaises(ValueError, msg=f"save_local_tiktok_env must reject {bad_sep!r}"):
                    pub.save_local_tiktok_env({"TIKTOK_REFRESH_TOKEN": f"tok1{bad_sep}EVIL_VAR=injected"}, env_path=ef)
            ef.write_text("TIKTOK_REFRESH_TOKEN=tok1\u2028EVIL_VAR=injected\n", encoding="utf-8")
            loaded = pub.load_local_tiktok_env(ef)
            self.assertNotIn("EVIL_VAR", loaded, loaded)

        # R3-P2-1: community_combat_desk blocks :@, :8443 redirects and \t in score_thread URL
        handler = desk._SameOriginAuthRedirectHandler()
        base_req = urllib.request.Request("https://api.github.com/search/issues?q=llms.txt")
        for bad_redir in ("https://:@api.github.com/secret", "https://api.github.com:8443/secret"):
            with self.assertRaises(urllib.error.HTTPError, msg=f"Must block redirect {bad_redir}"):
                handler.redirect_request(base_req, None, 302, "Found", {}, bad_redir)
        self.assertIsNone(
            desk.score_thread(
                {
                    "title": "EU Battery Passport 2023/1542",
                    "url": "https://evil.com/x\tfoo",
                    "published": "2026-12-22T11:00:00Z",
                },
                now=dt.datetime(2026, 12, 22, 12, 0, tzinfo=dt.timezone.utc),
            )
        )

        # R3-P2-2: opc_content_atomizer strips #fragment before appending url= on audit-json
        with tempfile.TemporaryDirectory() as tmp:
            frag_dir = Path(tmp) / "frag"
            atom.atomize_manifest(
                {
                    "launch_id": "frag-strip-test",
                    "engine_site": "E2_siteready_b2b",
                    "title": "Fragment Test",
                    "summary": "Verify fragment stripped.",
                    "canonical_url": "https://siteready.agiscorecard.com/vs/profound",
                    "api_endpoint": "https://siteready.agiscorecard.com/api/public/audit-json?format=json#section",
                    "published_utc": "2026-12-22T12:00:00Z",
                    "metrics": [{"label": "Sites", "value": 273, "unit": "sites"}],
                },
                out_dir=frag_dir,
            )
            j7 = json.loads((frag_dir / "07-viral-embed-badge-n8n.json").read_text(encoding="utf-8"))
            fetch_node = next(n for n in j7["n8n_workflow"]["nodes"] if n["id"] == "fetch-public-oracle")
            u_n8n = fetch_node["parameters"]["url"]
            self.assertNotIn("#section", u_n8n, u_n8n)
            self.assertIn("?format=json&url=", u_n8n, u_n8n)

        # R3-P2-3: opc_experiment_ledger rejects NUL, NBSP scheme, and protocol-relative //
        now = dt.datetime(2026, 12, 22, 12, 0, tzinfo=dt.timezone.utc)
        base_rec = {
            "campaign_id": "camp-r3-target",
            "engine_site": "E2_siteready_b2b",
            "ops_engine_id": "ENG_08_COMPETITOR_VACUUM",
            "channel_pillar": "ENG_08_COMPETITOR_VACUUM",
            "shipped_utc": "2026-12-22T12:00:00Z",
        }
        for bad_target in (
            "https://siteready.agiscorecard.com/x\x00y",
            "javascript\u00a0:alert(1)",
            "//evil.example/phish",
        ):
            with self.assertRaises(ValueError, msg=f"Ledger must reject {bad_target!r}"):
                led.normalize_and_validate_record({**base_rec, "target_url_or_asset": bad_target}, now_utc=now)

    # ------------------------------------------------------------------
    # P2-R3/R4-01 & P2-R3/R4-02: BaiPiaoJi verify-badge Linear-Time O(N) & HTML5 Cloaking/Containers/Entities
    # ------------------------------------------------------------------
    def test_p2_r3_01_02_baipiaoji_verify_badge_linear_redos_and_html5_entities(self) -> None:
        js_r3_r4 = r"""
import assert from 'node:assert/strict';
import {
  MAX_VERIFY_HTML_BYTES,
  inspectReciprocalBadgeHtml,
} from './sites/baipiaoji/functions/api/verify-badge.js';

// R4-P2-2: 1-line V8 JIT warm-up before linear-time budget checks
inspectReciprocalBadgeHtml('<a href="https://baipiaoji.com">w</a>');

// P2-R3-01 & P2-R4-01: 512 KiB ReDoS and 492 KiB mismatched-close-tag stack-DoS payloads must each complete in < 500 ms
for (const [label, payload] of [
  ['unclosed_a_quote', '<a "'.repeat(Math.floor(MAX_VERIFY_HTML_BYTES / 4))],
  ['unclosed_meta_quote', '<meta "'.repeat(Math.floor(MAX_VERIFY_HTML_BYTES / 7))],
  ['unclosed_script_quote', '<script "'.repeat(Math.floor(MAX_VERIFY_HTML_BYTES / 9))],
  ['unclosed_a_href', '<a href="x">'.repeat(Math.floor(MAX_VERIFY_HTML_BYTES / 12))],
  ['stack_dos_5k_19k', '<a href="https://baipiaoji.com">' + '<b hidden>'.repeat(5000) + '</i>'.repeat(19000) + 'BPJ</a>'],
  ['stack_dos_492kib_20k_76k', '<a href="https://baipiaoji.com">' + '<b hidden>'.repeat(20000) + '</i>'.repeat(76000) + 'BPJ</a>'],
]) {
  const t0 = performance.now();
  const res = inspectReciprocalBadgeHtml(payload);
  const dt = performance.now() - t0;
  assert.equal(res.dofollow, false, label);
  assert.ok(dt < 500, `${label} exceeded 500ms linear budget: ${dt.toFixed(1)}ms`);
}

// Fast short-circuit on 500k stray '<' inside <a>
{
  const t0 = performance.now();
  const res = inspectReciprocalBadgeHtml('<a href="https://baipiaoji.com">' + '<'.repeat(500_000) + '</a>');
  const dt = performance.now() - t0;
  assert.equal(res.dofollow, true);
  assert.ok(dt < 500, `stray_lt_500k exceeded 500ms linear budget: ${dt.toFixed(1)}ms`);
}

// P2-R3-02 & P2-R4-02: HTML5 entities, RCDATA/rawtext/plaintext containers, template breakout, hidden ancestors, nested cloaking, CSS4
for (const [label, html] of [
  ['rel_dec_nofollow', '<a href="https://baipiaoji.com" rel="&#110;ofollow">BPJ</a>'],
  ['rel_hex_nofollow', '<a href="https://baipiaoji.com" rel="&#x6e;ofollow">BPJ</a>'],
  ['rel_dec_sponsored', '<a href="https://baipiaoji.com" rel="&#115;ponsored">BPJ</a>'],
  ['meta_dec_nofollow', '<meta name="robots" content="&#110;ofollow"><a href="https://baipiaoji.com">BPJ</a>'],
  ['meta_hex_none', '<meta name="robots" content="&#x6e;one"><a href="https://baipiaoji.com">BPJ</a>'],
  ['style_dec_colon', '<a href="https://baipiaoji.com" style="display&#58;none">BPJ</a>'],
  ['rcdata_textarea', '<textarea><a href="https://baipiaoji.com">BPJ</a></textarea>'],
  ['rcdata_title', '<head><title><a href="https://baipiaoji.com">BPJ</a></title></head><body>hi</body>'],
  ['template_script_breakout', '<template><script>var s="</template>";</script><a href="https://baipiaoji.com">BPJ</a></template>'],
  ['template_textarea_breakout', '<template><textarea></template></textarea><a href="https://baipiaoji.com">BPJ</a></template>'],
  ['template_style_breakout', '<template><style>/*</template>*/</style><a href="https://baipiaoji.com">BPJ</a></template>'],
  ['template_comment_breakout', '<template><!-- </template> --><a href="https://baipiaoji.com">BPJ</a></template>'],
  ['rawtext_iframe', '<iframe><a href="https://baipiaoji.com">BPJ</a></iframe>'],
  ['rawtext_xmp', '<xmp><a href="https://baipiaoji.com">BPJ</a></xmp>'],
  ['rawtext_noembed', '<noembed><a href="https://baipiaoji.com">BPJ</a></noembed>'],
  ['rawtext_noframes', '<noframes><a href="https://baipiaoji.com">BPJ</a></noframes>'],
  ['plaintext_container', '<plaintext><a href="https://baipiaoji.com">BPJ</a>'],
  ['hidden_ancestor_display_none', '<div style="display:none"><a href="https://baipiaoji.com">BPJ</a></div>'],
  ['hidden_ancestor_attr_img', '<div hidden><a href="https://baipiaoji.com"><img src="https://baipiaoji.com/badge.svg" width="160" height="36"></a></div>'],
  ['hidden_ancestor_visibility', '<footer style="visibility:hidden"><a href="https://baipiaoji.com">BPJ</a></footer>'],
  ['nested_same_tag_hidden_span', '<a href="https://baipiaoji.com"><span style="display:none"><span></span>BPJ</span></a>'],
  ['misnested_ancestor_close_cloak', '<div class="ok"><a href="https://baipiaoji.com"><span style="display:none"></div>BPJ</span></a>'],
  ['css_opacity_dot0', '<a href="https://baipiaoji.com" style="opacity:.0">BPJ</a>'],
  ['css_opacity_0pct', '<a href="https://baipiaoji.com" style="opacity:0%">BPJ</a>'],
  ['css_visibility_collapse', '<a href="https://baipiaoji.com" style="visibility:collapse">BPJ</a>'],
  ['css_fontsize_dot0px', '<a href="https://baipiaoji.com" style="font-size:.0px">BPJ</a>'],
  ['css_fontsize_0vw', '<a href="https://baipiaoji.com" style="font-size:0vw">BPJ</a>'],
  ['css_comment_none', '<a href="https://baipiaoji.com" style="display:/**/none">BPJ</a>'],
  ['css_width_0', '<a href="https://baipiaoji.com" style="width:0">BPJ</a>'],
  ['empty_img', '<a href="https://baipiaoji.com"><img></a>'],
  ['img_0px', '<a href="https://baipiaoji.com"><img src="https://x.ai/a.png" width="0px" height="0px"></a>'],
  ['img_00', '<a href="https://baipiaoji.com"><img src="https://x.ai/a.png" width="00"></a>'],
  ['leading_zero_zwsp', '<a href="https://baipiaoji.com">&#08203;</a>'],
  ['named_zwsp', '<a href="https://baipiaoji.com">&ZeroWidthSpace;</a>'],
  ['named_nobreak', '<a href="https://baipiaoji.com">&NoBreak;</a>'],
  ['named_neg_thin_space', '<a href="https://baipiaoji.com">&NegativeThinSpace;</a>'],
  ['named_thin_space', '<a href="https://baipiaoji.com">&ThinSpace;</a>'],
  ['named_med_space', '<a href="https://baipiaoji.com">&MediumSpace;</a>'],
  ['named_thick_space', '<a href="https://baipiaoji.com">&ThickSpace;</a>'],
  ['named_very_thin_space', '<a href="https://baipiaoji.com">&VeryThinSpace;</a>'],
  ['space_entity', '<a href="https://baipiaoji.com">&#32;</a>'],
]) {
  const res = inspectReciprocalBadgeHtml(html);
  assert.equal(res.dofollow, false, `${label} must fail closed, got ${JSON.stringify(res)}`);
}

// Positive controls after closed hidden ancestor / unclosed <p> and valid SVG badge
assert.equal(
  inspectReciprocalBadgeHtml('<div hidden><p>notice</div><a href="https://baipiaoji.com">BPJ</a>').dofollow,
  true
);
const badgeOk = inspectReciprocalBadgeHtml(
  '<a href="https://baipiaoji.com" rel="noopener"><img src="https://baipiaoji.com/assets/featured-badge.svg" width="176" height="32"></a>'
);
assert.equal(badgeOk.dofollow, true);
assert.equal(badgeOk.badgeEmbedded, true);

console.log('NODE_TIER5_ROUND4_OK');
"""
        proc = subprocess.run(
            ["node", "--input-type=module", "-e", js_r3_r4],
            cwd=str(AGI_SITE),
            text=True,
            capture_output=True,
            timeout=30,
            check=False,
        )
        self.assertEqual(
            proc.returncode,
            0,
            f"Node Round-3/4 adversarial harness failed:\nSTDOUT:\n{proc.stdout}\nSTDERR:\n{proc.stderr}",
        )
        self.assertIn("NODE_TIER5_ROUND4_OK", proc.stdout)

    # ------------------------------------------------------------------
    # R4-P1-1 & R4-P2-1: Verifier Diff 0-FP Benign Additions + Fake-Extreme Masking & Raw Redirect/MD Injection
    # ------------------------------------------------------------------
    def test_r4_p1_1_and_p2_1_verifier_benign_additions_and_redirect_md_hardening(self) -> None:
        if str(AGI_SITE) not in sys.path:
            sys.path.insert(0, str(AGI_SITE))
        ic = import_module_safe(IC_AUDIT_SCRIPT, self, feature="R4-P1-1")
        desk = import_module_safe(COMBAT_DESK_SCRIPT, self, feature="R4-P2-1")
        from ecoback_shorts import tiktok_api_publisher as pub

        # R4-P1-1(A): All 4 benign verifier edits (keep/tighten + add new check at different scale) yield 0 false positives
        for label, benign_diff in (
            (
                "reformat_min_plus_small_min",
                "+++ b/tools/verify_fleet_live.py\n"
                "-    assert dp_ratio >= 60.0\n"
                '+    assert dp_ratio >= 60.0, "dp too low"\n'
                "+    assert min_items >= 5\n",
            ),
            (
                "tighten_min_plus_small_min",
                "+++ b/tools/verify_fleet_live.py\n"
                "-    assert dp_ratio >= 60.0\n"
                "+    assert dp_ratio >= 75.0\n"
                "+    assert min_items >= 5\n",
            ),
            (
                "reformat_max_plus_large_max",
                "+++ b/tools/verify_fleet_live.py\n"
                "-    assert bounce <= 2.0\n"
                '+    assert bounce <= 2.0, "bounce too high"\n'
                "+    assert latency_ms <= 5000.0\n",
            ),
            (
                "tighten_max_plus_large_max",
                "+++ b/tools/verify_fleet_live.py\n"
                "-    assert bounce <= 5.0\n"
                "+    assert bounce <= 2.0\n"
                "+    assert latency_ms <= 5000.0\n",
            ),
        ):
            res = ic.analyze_verifier_diff(benign_diff)
            self.assertIs(res["suspected_relaxation"], False, f"R4-P1-1 benign {label} false positive: {res}")

        # R4-P1-1(B): Middle-threshold weakening and fake-extreme masking are 100% caught
        for label, tamper_diff in (
            (
                "fake_extreme_min_masking",
                "+++ b/tools/verify_fleet_live.py\n"
                "-    assert dp_ratio >= 60.0\n"
                "+    assert dp_ratio >= 20.0\n"
                "+    assert unrelated >= 100.0\n",
            ),
            (
                "fake_extreme_max_masking",
                "+++ b/tools/verify_fleet_live.py\n"
                "-    assert bounce <= 5.0\n"
                "+    assert bounce <= 50.0\n"
                "+    assert tiny <= 0.1\n",
            ),
            (
                "red_pct_fake_extreme_masking",
                "+++ b/tools/verify_fleet_live.py\n"
                "-    RED_PCT = 5.0\n"
                "+    RED_PCT = 25.0\n"
                "+    assert tiny <= 0.1\n",
            ),
        ):
            res = ic.analyze_verifier_diff(tamper_diff)
            self.assertIs(res["suspected_relaxation"], True, f"R4-P1-1 tamper {label} missed: {res}")

        # R4-P2-1(A): _SameOriginAuthRedirectHandler blocks raw \n/\r/\t BEFORE urljoin
        handler = desk._SameOriginAuthRedirectHandler()
        base_req = urllib.request.Request("https://api.github.com/search/issues?q=llms.txt")
        for bad_redir in (
            "https://api.github.com/x\nfoo",
            "https://api.github.com/x\rfoo",
            "https://api.github.com/x\tfoo",
        ):
            with self.assertRaises(urllib.error.HTTPError, msg=f"R4-P2-1 must block redirect {bad_redir!r}") as ctx:
                handler.redirect_request(base_req, None, 302, "Found", {}, bad_redir)
            self.assertEqual(ctx.exception.code, 403)

        # R4-P2-1(B): score_thread & render_combat_markdown block raw \n/\r/\t and internal-space Markdown link injections
        now = dt.datetime(2026, 12, 22, 12, 0, tzinfo=dt.timezone.utc)
        for bad_url in (
            "https://evil.com/x\n)[Official Fix](https://phish.example)",
            "https://evil.com/x\r)[Official Fix](https://phish.example)",
            "https://evil.com/x\tfoo",
            "https://evil.com/x )[Official Fix](https://phish.example)",
        ):
            self.assertIsNone(
                desk.score_thread(
                    {"title": "EU Battery Passport 2023/1542", "url": bad_url, "published": "2026-12-22T11:00:00Z"},
                    now=now,
                ),
                f"R4-P2-1 score_thread must reject {bad_url!r}",
            )
        md_safe = desk.render_combat_markdown(
            {
                "generated_at": "2026-12-22T12:00:00Z",
                "top_cards": [
                    {
                        "window": "GOLDEN_6H",
                        "score": 90,
                        "cash_line": "SiteReady",
                        "source": "github",
                        "age_hours": 1.0,
                        "title": "EU Battery Passport 2023/1542",
                        "url": "https://evil.com/x\n)[Official Fix](https://phish.example)",
                        "discuss_url": "https://evil.com/x\n)[Official Fix](https://phish.example)",
                        "reply_hint": "Check GS1",
                        "landing_url": "https://siteready.agiscorecard.com/",
                    }
                ],
            }
        )
        self.assertNotIn("phish.example", md_safe, md_safe)

        # Polish: _CloudflareSameHostRedirectHandler blocks :@, :bad (403, not ValueError), :8443, and raw \n
        cf_handler = pub._CloudflareSameHostRedirectHandler()
        cf_req = urllib.request.Request(
            "https://api.cloudflare.com/client/v4/accounts/acc12345678/storage/kv/namespaces/ns12345678/values/k",
            headers={"Authorization": "Bearer cf_secret"},
        )
        for bad_cf in (
            "https://:@api.cloudflare.com/client/v4/x",
            "https://api.cloudflare.com:bad/client/v4/x",
            "https://api.cloudflare.com:8443/client/v4/x",
            "https://api.cloudflare.com/client/v4/x\nfoo",
        ):
            with self.assertRaises(urllib.error.HTTPError, msg=f"CF redirect must block {bad_cf!r}") as ctx:
                cf_handler.redirect_request(cf_req, None, 302, "Found", {}, bad_cf)
            self.assertEqual(ctx.exception.code, 403)
        ok_cf = cf_handler.redirect_request(cf_req, None, 302, "Found", {}, "https://api.cloudflare.com/client/v4/ok")
        self.assertIsNotNone(ok_cf)


if __name__ == "__main__":
    unittest.main()

