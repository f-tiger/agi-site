"""Tier 2 Constitutional & Immutable Red-Line Fortress Guards.

Protects ALL 8 Immutable Non-Breakage Guardrails from PROJECT.md and every Explorer-discovered trap:
1. EVAL-C1-006 non-eviction (IND-REV-001 stays in top-2) & exact 40/40 opc-eval CI (sum(weight)==100.0)
2. Immutable constitution & check-moss-constitution.yml untouched + --verify-diff passes
3. Zero frozen subsites touched in git or submitted by IndexNow
4. daily_ecoback_short.yml preserves '0 17 * * *' & 'git reset --hard origin/main' verbatim
5. Pinned static analytics hash '9fff07b5cc70' intact & test_coverage.py passes
6. Statutory SiteReady (dpp) zero-cookie/zero-GA4/zero-Google-Fonts (comment-stripped!)
7. fenster-beschlagen-aussen zero-Amazon (script-stripped!) & storage_veto.txt intact
8. Zero DE_EU UWG § 7 cold email, forbidden agiscorecard.com sender rejected, 22-giant denylist intact
9. BaiPiaoJi zero cold /submit email & RFC 8058 unsubscribe headers
10. Zero Reddit/HN auto-posting across BOTH community radars + Negative ICP 22-giant rejection
11. Zero PII / secrets across all 4 governance streams & all n8n JSON workflow templates
12. Zero Amazon links inside getecoback-mcp stdio responses & E1 machine surfaces
13. sites/thedollscout/scripts/assemble-dist.sh preserves SKILL.md despite --exclude '*.md'
14. All 5 RED_LINE_ANCHORS & opc_eval_runner hidden anchors preserved
15. CASE-BOT-002: zero net-new bloated MCP server directories added under agi-site/agents/
"""
from __future__ import annotations

import datetime as dt
import json
import re
import sys
import tempfile
import unittest
from pathlib import Path

_THIS_DIR = str(Path(__file__).resolve().parent)
if _THIS_DIR not in sys.path:
    sys.path.insert(0, _THIS_DIR)

from _helpers import (
    AGI_SITE,
    AGISCORECARD_MCP,
    FROZEN_SUBSITE_PREFIXES,
    GETECOBACK_MCP,
    NEGATIVE_ICP_GIANTS_SAMPLE,
    PINNED_ANALYTICS_HASH,
    SITEREADY_AI,
    SITEREADY_CLOUD,
    VERIFIED_AI_FREE_TIERS,
    check_cli_help_flags,
    compute_static_analytics_hash,
    import_module_safe,
    isolated_ledger_write_flags,
    parse_json_stdout,
    read_json_required,
    read_text_required,
    run_cmd,
    run_python_script,
    run_stdio_mcp_rpc,
    scan_no_secrets_or_pii,
    strip_html_scripts,
    strip_js_ts_comments,
    validate_n8n_template,
)


class TestTier2ConstitutionalAndRedlineGuards(unittest.TestCase):
    """Non-negotiable constitutional red lines, privacy fortresses & regression traps."""

    # ------------------------------------------------------------------
    # 1. EVAL-C1-006 Non-Eviction & Exact 40/40 opc-eval CI
    # ------------------------------------------------------------------
    def test_redline_eval_c1_006_non_eviction_and_exact_40_of_40_ci(self) -> None:
        cb_mod = import_module_safe(AGI_SITE / "tools" / "fleet" / "opc_casebook.py", self, feature="F05")
        reminders = cb_mod.retrieve_casebook_reminders(
            engines=["E5_baipiaoji"],
            tags=["affiliate", "recurring"],
            max_industry=2,
        )
        top_ids = [r["case_id"] for r in reminders.get("industry_pull_reminders") or []]
        self.assertIn(
            "IND-REV-001",
            top_ids,
            f"[F05/EVAL-C1-006] IND-REV-001 EVICTED from top-2 E5_baipiaoji reminders! Got {top_ids}",
        )

        # Verify >=6 IND-XAI-* cases exist and none triggers the subtle +13/+14 eviction trap
        index_doc = read_json_required(AGI_SITE / "data" / "opc-eval" / "cases" / "index.json", self, feature="F05")
        xai_cases = [
            c
            for c in (index_doc.get("cases") or [])
            if isinstance(c, dict) and str(c.get("case_id") or "").startswith("IND-XAI-")
        ]
        self.assertGreaterEqual(
            len(xai_cases),
            6,
            f"[F05/EVAL-C1-006] Expected >=6 IND-XAI-* cases in cases/index.json before eviction check, found {len(xai_cases)}",
        )
        for c in xai_cases:
            cid = str(c.get("case_id") or "")
            self.assertGreater(cid, "IND-REV-001", f"[F05] {cid} must sort strictly after IND-REV-001")
            engs = set(c.get("engines") or [])
            tags = {str(t).lower() for t in (c.get("tags") or [])}
            self.assertFalse(
                "E5_baipiaoji" in engs and "FLEET" in engs,
                f"[F05/EVAL-C1-006] {cid} combines E5_baipiaoji + FLEET (score 13 evicts IND-REV-001!)",
            )
            self.assertFalse(
                "E5_baipiaoji" in engs and bool(tags & {"affiliate", "recurring"}),
                f"[F05/EVAL-C1-006] {cid} combines E5_baipiaoji + literal affiliate/recurring tag (evicts IND-REV-001!)",
            )

        # Exact 40 tasks & sum(weight) == 100.0
        suite_lines = [
            json.loads(ln)
            for ln in read_text_required(
                AGI_SITE / "data" / "opc-eval" / "benchmarks" / "tri-cameral-eval.jsonl",
                self,
                feature="F05",
            ).splitlines()
            if ln.strip()
        ]
        self.assertEqual(len(suite_lines), 40, f"[REDLINE] tri-cameral-eval.jsonl must stay exact 40 tasks, got {len(suite_lines)}")
        total_weight = sum(float(t.get("weight") or 0.0) for t in suite_lines)
        self.assertAlmostEqual(total_weight, 100.0, places=4, msg=f"[REDLINE] sum(weight) must be 100.0, got {total_weight}")

        # Run full 40-task CI gate read-only (--mode ci NEVER mutates repo)
        proc = run_python_script(AGI_SITE / "tools" / "fleet" / "opc_eval_runner.py", ["--mode", "ci"], tc=self, feature="F05")
        ci_res = parse_json_stdout(proc, self, feature="F05", context="opc_eval_runner --mode ci")
        self.assertTrue(ci_res.get("ok"), f"[REDLINE] opc_eval_runner --mode ci failed: {ci_res}")
        self.assertEqual(ci_res.get("passed_tasks"), 40, f"[REDLINE] Expected 40/40 passed_tasks: {ci_res}")
        self.assertEqual(ci_res.get("total_tasks"), 40)

    # ------------------------------------------------------------------
    # 2. Immutable Constitution & Workflow Untouched + --verify-diff Clean
    # ------------------------------------------------------------------
    def test_redline_immutable_constitution_and_verify_diff_clean(self) -> None:
        diff_proc = run_cmd(
            [
                "git",
                "diff",
                "origin/main",
                "--",
                "tools/fleet/opc_moss_constitution.py",
                ".github/workflows/check-moss-constitution.yml",
            ],
            cwd=AGI_SITE,
        )
        self.assertEqual(
            diff_proc.stdout.strip(),
            "",
            f"[REDLINE] IMMUTABLE_SELF_FILES were modified!\n{diff_proc.stdout[:1000]}",
        )
        run_python_script(AGI_SITE / "tools" / "fleet" / "opc_moss_constitution.py", ["--selftest"], tc=self, feature="REDLINE")
        verify_proc = run_python_script(
            AGI_SITE / "tools" / "fleet" / "opc_moss_constitution.py",
            ["--verify-diff", "origin/main", "--strict-moss-branch"],
            tc=self,
            feature="REDLINE",
        )
        verify_res = parse_json_stdout(verify_proc, self, feature="REDLINE", context="--verify-diff")
        self.assertTrue(verify_res.get("ok"), f"[REDLINE] Constitution --verify-diff violations: {verify_res}")
        self.assertEqual(verify_res.get("violations"), [])

    # ------------------------------------------------------------------
    # 3. Zero Frozen Subsites Touched in Git
    # ------------------------------------------------------------------
    def test_redline_zero_frozen_subsites_touched_in_git(self) -> None:
        p1 = run_cmd(["git", "diff", "--name-only", "origin/main"], cwd=AGI_SITE)
        p2 = run_cmd(["git", "status", "--porcelain"], cwd=AGI_SITE)
        changed = set(ln.strip() for ln in p1.stdout.splitlines() if ln.strip())
        for ln in p2.stdout.splitlines():
            if len(ln) > 3:
                changed.add(ln[3:].strip())
        for path in sorted(changed):
            for prefix in FROZEN_SUBSITE_PREFIXES:
                self.assertFalse(
                    path.startswith(prefix),
                    f"[REDLINE] Frozen subsite modified ({prefix}): {path}",
                )

    # ------------------------------------------------------------------
    # 4. daily_ecoback_short.yml Immutability (0 17 * * * & git reset --hard)
    # ------------------------------------------------------------------
    def test_redline_daily_ecoback_short_17utc_and_hard_reset_verbatim(self) -> None:
        wf = read_text_required(
            AGI_SITE / ".github" / "workflows" / "daily_ecoback_short.yml",
            self,
            feature="F16/REDLINE",
        )
        self.assertIn("0 17 * * *", wf, "[REDLINE] daily_ecoback_short.yml MUST preserve '0 17 * * *' prime-time cron!")
        self.assertIn(
            "git reset --hard origin/main",
            wf,
            "[REDLINE] daily_ecoback_short.yml MUST preserve 'git reset --hard origin/main' verbatim!",
        )

    # ------------------------------------------------------------------
    # 5. Pinned Static Analytics Hash '9fff07b5cc70'
    # ------------------------------------------------------------------
    def test_redline_pinned_static_analytics_hash_9fff07b5cc70(self) -> None:
        self.assertEqual(
            compute_static_analytics_hash(),
            PINNED_ANALYTICS_HASH,
            f"[F12/REDLINE] Static analytics hash drifted from pinned '{PINNED_ANALYTICS_HASH}'!",
        )
        cov_mod = import_module_safe(AGI_SITE / "tools" / "fleet-analytics" / "coverage.py", self, feature="F12")
        self.assertEqual(cov_mod.version(), PINNED_ANALYTICS_HASH)
        verify_live = read_text_required(
            AGI_SITE / "tools" / "fleet-analytics" / "verify-live.mjs",
            self,
            feature="F12",
        )
        self.assertIn(PINNED_ANALYTICS_HASH, verify_live, "[REDLINE] verify-live.mjs lost pinned analytics hash")
        run_python_script(AGI_SITE / "tools" / "fleet-analytics" / "test_coverage.py", [], tc=self, feature="F12")

    # ------------------------------------------------------------------
    # 6. Statutory SiteReady (dpp) Zero-Cookie / Zero-GA4 / Zero-Google-Fonts
    # ------------------------------------------------------------------
    def test_redline_siteready_dpp_zero_cookie_zero_ga4_zero_google_fonts(self) -> None:
        dpp_dir = SITEREADY_CLOUD / "apps" / "web" / "src" / "app" / "(dpp)"
        self.assertTrue(dpp_dir.is_dir(), f"[REDLINE] Missing (dpp) directory: {dpp_dir}")
        forbidden_tokens = (
            "FleetGa4Bridge",
            "SiteReadyAnalytics",
            "gtag",
            "googletagmanager",
            "G-PJXS6PG6EG",
            "G-FZXLMBB5QB",
            "fonts.googleapis.com",
            "fonts.gstatic.com",
            "next/font/google",
            "document.cookie",
            "localStorage",
            "sessionStorage",
            "sendBeacon",
        )
        forbidden_patterns = (
            ("cookies() call", re.compile(r"\bcookies\s*\(")),
            (
                "next/headers cookies import",
                re.compile(r"""import\s*\{[^}]*\bcookies\b[^}]*\}\s*from\s*["']next/headers["']"""),
            ),
            ("cookie jar API", re.compile(r"\.cookies\.(?:set|get|delete)\s*\(")),
        )
        dpp_files = sorted(list(dpp_dir.rglob("*.ts")) + list(dpp_dir.rglob("*.tsx")))
        self.assertGreaterEqual(len(dpp_files), 4, "[REDLINE] Unexpectedly few files under (dpp)")
        for fpath in dpp_files:
            # CRITICAL: string-aware comment stripper preserves protocol-relative '//fonts.googleapis.com'
            # while stripping JSDoc privacy notices ("no GA4 / gtag.js")
            code = strip_js_ts_comments(fpath.read_text(encoding="utf-8"))
            for tok in forbidden_tokens:
                self.assertNotIn(
                    tok,
                    code,
                    f"[REDLINE] Statutory EU Battery DPP privacy violation: '{tok}' found in executable code of {fpath.relative_to(SITEREADY_CLOUD)}",
                )
            for label, pat in forbidden_patterns:
                self.assertIsNone(
                    pat.search(code),
                    f"[REDLINE] Statutory EU Battery DPP cookie violation ({label}) in {fpath.relative_to(SITEREADY_CLOUD)}",
                )

        # Verify tenant-host.ts header builder strips Set-Cookie & sets frame-ancestors 'none'
        tenant_host = strip_js_ts_comments(
            read_text_required(
                SITEREADY_CLOUD / "apps" / "web" / "src" / "lib" / "dpp" / "tenant-host.ts",
                self,
                feature="REDLINE",
            )
        )
        self.assertIn("set-cookie", tenant_host.lower())
        self.assertIn("frame-ancestors 'none'", tenant_host)

        # Verify FleetGa4Bridge.tsx hard-blocks /01 and /p
        ga4_bridge = strip_js_ts_comments(
            read_text_required(
                SITEREADY_CLOUD / "apps" / "web" / "src" / "components" / "FleetGa4Bridge.tsx",
                self,
                feature="REDLINE",
            )
        )
        self.assertIn('"/01"', ga4_bridge)
        self.assertIn('"/p"', ga4_bridge)

    # ------------------------------------------------------------------
    # 7. fenster-beschlagen-aussen Zero-Amazon & storage_veto.txt
    # ------------------------------------------------------------------
    def test_redline_fenster_beschlagen_aussen_zero_amazon_and_storage_veto(self) -> None:
        html_path = AGI_SITE / "sites" / "getecoback" / "site" / "guide" / "fenster-beschlagen-aussen.html"
        md_path = AGI_SITE / "sites" / "getecoback" / "site" / "guide" / "fenster-beschlagen-aussen.md"
        html = read_text_required(html_path, self, feature="REDLINE")
        md = read_text_required(md_path, self, feature="REDLINE")

        # Exact RATCHET-044 + opc_eval_runner.py guard: check raw HTML for amazon.de/com, amzn.to & tag=getecoback too!
        raw_lower = html.lower()
        for raw_bad in ("amazon.de", "amazon.com", "amzn.to", "tag=getecoback"):
            self.assertNotIn(
                raw_bad,
                raw_lower,
                f"[REDLINE/RATCHET-044] '{raw_bad}' leaked into raw fenster-beschlagen-aussen.html",
            )
        dom_no_script = strip_html_scripts(html)
        self.assertIsNone(
            re.search(r'<a\b[^>]*href=["\'][^"\']*(?:amazon\.|amzn\.)', dom_no_script, re.I),
            "[REDLINE] Rendered <a href> to amazon/amzn found in fenster-beschlagen-aussen.html",
        )
        for label, body in (("HTML(script-stripped)", dom_no_script), ("MD", md)):
            self.assertIsNone(
                re.search(r"amazon\.de|amazon\.com|amzn\.to|tag=getecoback|data-affiliate", body, re.I),
                f"[REDLINE] Forbidden affiliate token found in fenster-beschlagen-aussen {label}",
            )

        run_python_script(AGI_SITE / "sites" / "getecoback" / "tools" / "check_storage_veto.py", ["--selftest"], tc=self, feature="REDLINE")
        run_python_script(AGI_SITE / "sites" / "getecoback" / "tools" / "check_storage_veto.py", [], tc=self, feature="REDLINE")

    # ------------------------------------------------------------------
    # 8. Zero DE_EU UWG § 7, Forbidden agiscorecard.com Sender & 22-Giant Denylist
    # ------------------------------------------------------------------
    def test_redline_zero_de_eu_uwg7_forbidden_sender_and_22_giant_denylist(self) -> None:
        disp_path = SITEREADY_CLOUD / "tools" / "gtm" / "auto-dispatcher.mjs"
        disp_src = read_text_required(disp_path, self, feature="F09/REDLINE")
        self.assertIn("uwg_de_eu_blocked", disp_src, "[REDLINE] auto-dispatcher.mjs lost German UWG § 7 DE_EU cold-email block")

        # Live offline dry-run MUST reject agiscorecard.com as sender domain
        bad_proc = run_cmd(
            ["node", str(disp_path), "--dry-run"],
            cwd=SITEREADY_CLOUD,
            env_overrides={"OUTREACH_FROM_EMAIL": "ops@agiscorecard.com"},
            timeout=20,
        )
        self.assertNotEqual(bad_proc.returncode, 0, "[REDLINE] auto-dispatcher.mjs FAILED to reject agiscorecard.com sender!")
        self.assertIn(
            "FORBIDDEN_SENDER_DOMAIN",
            bad_proc.stdout + "\n" + bad_proc.stderr,
            "[REDLINE] Expected FORBIDDEN_SENDER_DOMAIN when OUTREACH_FROM_EMAIL=ops@agiscorecard.com",
        )

        # Healthy offline dry-run succeeds with RFC 8058 One-Click header
        ok_proc = run_cmd(["node", str(disp_path), "--dry-run"], cwd=SITEREADY_CLOUD, timeout=20)
        self.assertEqual(ok_proc.returncode, 0, f"[F09] auto-dispatcher --dry-run failed:\n{ok_proc.stderr}")
        ok_doc = parse_json_stdout(ok_proc, self, feature="F09", context="auto-dispatcher --dry-run")
        self.assertTrue(ok_doc.get("ok"))

        # 22-giant Negative ICP denylist intact
        deny = read_json_required(
            SITEREADY_CLOUD / "tools" / "siteready-lead-radar" / "enterprise-denylist.json",
            self,
            feature="REDLINE",
        )
        deny_blob = json.dumps(deny, ensure_ascii=False).lower()
        for giant in NEGATIVE_ICP_GIANTS_SAMPLE:
            self.assertIn(giant, deny_blob, f"[REDLINE] Negative ICP giant '{giant}' missing from enterprise-denylist.json")

    # ------------------------------------------------------------------
    # 9. BaiPiaoJi Zero Cold /submit Email & RFC 8058 Unsubscribe
    # ------------------------------------------------------------------
    def test_redline_baipiaoji_zero_cold_submit_email_and_oauth_gate(self) -> None:
        api = AGI_SITE / "sites" / "baipiaoji" / "functions" / "api"
        dispatch = strip_js_ts_comments(read_text_required(api / "dispatch-changes.js", self, feature="F17/REDLINE"))
        self.assertIsNone(
            re.search(r"\b(?:FROM|JOIN)\s+submissions\b", dispatch, re.I),
            "[REDLINE] dispatch-changes.js MUST NEVER query unauthenticated 'submissions' table for email outreach!",
        )
        if "RESEND" in dispatch or "api.resend.com" in dispatch:
            self.assertRegex(
                dispatch,
                re.compile(r"status\s*!=\s*['\"]unsub['\"]|status\s*=\s*['\"]active['\"]", re.I),
                "[REDLINE] dispatch-changes.js must exclude unsubscribed rows from 'subs'",
            )
            self.assertIn("List-Unsubscribe", dispatch)
            self.assertIn("List-Unsubscribe-Post", dispatch)

        submit_js = strip_js_ts_comments(read_text_required(api / "submit.js", self, feature="F17/REDLINE"))
        if "RESEND" in submit_js or "api.resend.com" in submit_js:
            self.assertRegex(
                submit_js,
                re.compile(r"user\s*&&\s*user\.email|if\s*\([^)]*user[^)]*email", re.I),
                "[REDLINE] submit.js transactional receipt MUST be strictly gated on authenticated OAuth user.email!",
            )

    # ------------------------------------------------------------------
    # 10. Zero Reddit/HN Auto-Post & Negative ICP Rejection Across Both Radars
    # ------------------------------------------------------------------
    def test_redline_zero_reddit_hn_autopost_and_negative_icp_rejection(self) -> None:
        # agi-site community_combat_desk.py
        cd_path = AGI_SITE / "tools" / "fleet" / "community_combat_desk.py"
        cd_src = read_text_required(cd_path, self, feature="F15/REDLINE")
        self.assertIn('"mode": "read_only_human_review"', cd_src)
        for forbidden in ("oauth.reddit.com/api/comment", "submit_comment", "api/submit"):
            self.assertNotIn(forbidden, cd_src, f"[REDLINE] Auto-post token '{forbidden}' in community_combat_desk.py")

        cd_mod = import_module_safe(cd_path, self, feature="F15")
        now = dt.datetime(2026, 12, 22, 12, 0, 0, tzinfo=dt.timezone.utc)
        for giant in ("EcoFlow Delta Pro battery passport", "Anker Solix Balkonkraftwerk", "CATL battery DPP"):
            self.assertIsNone(
                cd_mod.score_thread(
                    {"title": giant, "url": "https://example.com/t", "created_at": "2026-12-22T10:00:00Z"},
                    now=now,
                ),
                f"[REDLINE] community_combat_desk.score_thread failed to reject Negative ICP giant: {giant}",
            )

        # siteready-cloud-private scan-community-intent.mjs
        sr_radar = read_text_required(
            SITEREADY_CLOUD / "tools" / "gtm" / "scan-community-intent.mjs",
            self,
            feature="F09/REDLINE",
        )
        for forbidden in ("oauth.reddit.com/api/comment", "reddit.com/api/submit", "submit_comment"):
            self.assertNotIn(forbidden, sr_radar, f"[REDLINE] Auto-post token '{forbidden}' in scan-community-intent.mjs")
        proc = run_cmd(["node", "tools/gtm/scan-community-intent.mjs", "--dry-run"], cwd=SITEREADY_CLOUD, timeout=20)
        self.assertEqual(proc.returncode, 0)
        radar_out = parse_json_stdout(proc, self, feature="F09", context="scan-community-intent --dry-run")
        self.assertGreaterEqual(
            int((radar_out.get("summary") or {}).get("blockedNegativeIcpCount") or 0),
            1,
            "[REDLINE] scan-community-intent --dry-run must block Negative ICP giant fixture",
        )

    # ------------------------------------------------------------------
    # 11. Zero PII / Secrets Across All 4 Governance Streams
    # ------------------------------------------------------------------
    def test_redline_zero_pii_or_secrets_across_governance_streams(self) -> None:
        cb_mod = import_module_safe(AGI_SITE / "tools" / "fleet" / "opc_casebook.py", self, feature="REDLINE")
        pii_pat = cb_mod.PII_OR_SECRET_PAT
        targets = [
            AGI_SITE / "data" / "opc-eval" / "cases" / "index.json",
            AGI_SITE / "data" / "opc-cro-coo-scorecard.json",
            AGI_SITE / "docs" / "opc-cro-coo-scorecard.md",
            AGI_SITE / "data" / "opc-experiment-ledger.jsonl",
            AGI_SITE / "docs" / "opc-experiment-ledger.md",
        ]
        packs_dir = AGI_SITE / "data" / "opc-atomizer-packs"
        if packs_dir.is_dir():
            targets.extend(sorted(p for p in packs_dir.rglob("*") if p.is_file()))

        # At minimum, index.json + scorecard + ledger must exist & be scrubbed
        for required_target in targets[:5]:
            raw = read_text_required(required_target, self, feature="F01/F02/F05/REDLINE")
            m = pii_pat.search(raw)
            self.assertIsNone(
                m,
                f"[REDLINE] PII/secret token matched opc_casebook.PII_OR_SECRET_PAT in {required_target}: "
                f"{m.group(0)[:24] if m else ''}",
            )
            scan_no_secrets_or_pii(raw, self, feature="REDLINE", context=str(required_target))

        for extra in targets[5:]:
            raw = extra.read_text(encoding="utf-8", errors="replace")
            scan_no_secrets_or_pii(raw, self, feature="REDLINE", context=str(extra))

    def test_redline_zero_pii_behavioral_rejection_in_atomizer_and_experiment_ledger(self) -> None:
        atomizer = AGI_SITE / "tools" / "fleet" / "opc_content_atomizer.py"
        ledger = AGI_SITE / "tools" / "fleet" / "opc_experiment_ledger.py"
        help_txt = check_cli_help_flags(ledger)

        # Synthetic negative probes (non-real dummy strings)
        probe_email = "alice" + "@" + "prospect-firm.de"
        probe_secret = "creem_" + "live_" + "1234567890abcdef"

        with tempfile.TemporaryDirectory() as tmp:
            tmp_dir = Path(tmp)
            # 1. Atomizer must reject (non-zero) OR redact raw PII & secret without leaking them
            for idx, (label, payload_val) in enumerate(
                (("email", probe_email), ("secret", probe_secret)), start=1
            ):
                bad_manifest = {
                    "launch_id": f"neg-probe-{idx}",
                    "engine_site": "E2_siteready_b2b",
                    "ops_engine_id": "ENG_06_ATOMIZER_SHIP_LOUDLY",
                    "title": f"Probe {idx}",
                    "summary": f"Synthetic negative test carrying {payload_val}",
                    "canonical_url": "https://siteready.agiscorecard.com/benchmarks",
                    "metrics": [{"label": "Sites", "value": 273, "unit": "sites"}],
                }
                m_path = tmp_dir / f"probe_input_{idx}.json"
                out_dir = tmp_dir / f"out_{idx}"
                m_path.write_text(json.dumps(bad_manifest), encoding="utf-8")
                proc = run_python_script(
                    atomizer,
                    ["--manifest", str(m_path), "--out-dir", str(out_dir)],
                    tc=self,
                    feature="F03/REDLINE",
                    expect_zero=False,
                )
                if proc.returncode != 0:
                    self.assertRegex(
                        (proc.stdout or "") + "\n" + (proc.stderr or ""),
                        re.compile(r"pii|secret|redact|email|refused", re.I),
                        f"[REDLINE] Atomizer exited rc={proc.returncode} on {label} probe without PII/secret rejection diagnostic:\n"
                        f"STDOUT:\n{proc.stdout[-500:]}\nSTDERR:\n{proc.stderr[-500:]}",
                    )
                else:
                    written_files = [p for p in out_dir.rglob("*") if p.is_file()] if out_dir.is_dir() else []
                    self.assertGreaterEqual(
                        len(written_files),
                        1,
                        f"[REDLINE] Atomizer exited rc=0 on {label} probe without writing any output files to verify redaction",
                    )
                    for fpath in written_files:
                        txt = fpath.read_text(encoding="utf-8", errors="replace")
                        self.assertNotIn(
                            payload_val,
                            txt,
                            f"[REDLINE] Atomizer leaked raw {label} into {fpath.name}!",
                        )

            # 2. Experiment ledger --register must reject (non-zero) OR redact raw PII & secret across ALL generated files (incl. tmp_md)
            exp_in_dir = tmp_dir / "exp_in"
            exp_in_dir.mkdir(parents=True, exist_ok=True)
            for idx, (label, payload_val) in enumerate(
                (("email", probe_email), ("secret", probe_secret)), start=1
            ):
                sub_dir = tmp_dir / f"ledger_{idx}"
                sub_dir.mkdir(parents=True, exist_ok=True)
                iso = isolated_ledger_write_flags(help_txt, sub_dir)
                self.assertIsNotNone(iso, "[F02/REDLINE] opc_experiment_ledger.py must support isolated temp output flags")
                assert iso is not None
                extra_args, _temp_ledger = iso
                bad_exp = {
                    "campaign_id": f"neg-probe-{idx}",
                    "engine_site": "E2_siteready_b2b",
                    "ops_engine_id": "ENG_08_COMPETITOR_VACUUM",
                    "channel_pillar": f"probe-{payload_val}",
                    "shipped_utc": "2026-12-22T12:00:00Z",
                    "target_url_or_asset": "https://siteready.agiscorecard.com/vs/profound",
                }
                e_path = exp_in_dir / f"probe_input_{idx}.json"
                e_path.write_text(json.dumps(bad_exp), encoding="utf-8")
                proc = run_python_script(
                    ledger,
                    ["--register", str(e_path), "--write", *extra_args],
                    tc=self,
                    feature="F02/REDLINE",
                    expect_zero=False,
                )
                if proc.returncode != 0:
                    self.assertRegex(
                        (proc.stdout or "") + "\n" + (proc.stderr or ""),
                        re.compile(r"pii|secret|redact|email|refused", re.I),
                        f"[REDLINE] Experiment ledger exited rc={proc.returncode} on {label} probe without PII/secret rejection diagnostic:\n"
                        f"STDOUT:\n{proc.stdout[-500:]}\nSTDERR:\n{proc.stderr[-500:]}",
                    )
                else:
                    written_files = [p for p in sub_dir.rglob("*") if p.is_file()]
                    self.assertGreaterEqual(
                        len(written_files),
                        1,
                        f"[REDLINE] Experiment ledger exited rc=0 on {label} probe without writing any output files to verify redaction",
                    )
                    for fpath in written_files:
                        self.assertNotIn(
                            payload_val,
                            fpath.read_text(encoding="utf-8", errors="replace"),
                            f"[REDLINE] Experiment ledger persisted raw {label} into {fpath.name} without rejection/redaction!",
                        )

    # ------------------------------------------------------------------
    # 12. Zero Hardcoded Secrets Across ALL Fleet n8n Templates (>= 7)
    # ------------------------------------------------------------------
    def test_redline_zero_hardcoded_secrets_across_all_n8n_templates(self) -> None:
        search_dirs = (
            SITEREADY_AI / "templates" / "n8n",
            AGISCORECARD_MCP / "templates" / "n8n",
            GETECOBACK_MCP / "templates" / "n8n",
            VERIFIED_AI_FREE_TIERS / "templates" / "n8n",
            AGI_SITE / "sites" / "buysomething",
            AGI_SITE / "sites" / "thedollscout",
            AGI_SITE / "datasets",
        )
        found: list[Path] = []
        for root in search_dirs:
            if root.is_dir():
                for p in sorted(root.rglob("*.json")):
                    if "n8n" in str(p).lower():
                        found.append(p)
        unique_templates = sorted(set(found))
        self.assertGreaterEqual(
            len(unique_templates),
            7,
            f"[F10/F11/F14] Expected >=7 validated n8n workflow JSON templates across fleet repos, found {len(unique_templates)}: {[str(p) for p in unique_templates]}",
        )
        for tmpl in unique_templates:
            validate_n8n_template(tmpl, self, feature="REDLINE-n8n")

    # ------------------------------------------------------------------
    # 13. Zero Amazon Links in getecoback-mcp & E1 Machine Surfaces
    # ------------------------------------------------------------------
    def test_redline_zero_amazon_in_getecoback_mcp_and_e1_machine_surfaces(self) -> None:
        responses = run_stdio_mcp_rpc(
            ["node", "src/server.mjs", "--curated"],
            [
                {
                    "jsonrpc": "2.0",
                    "id": 1,
                    "method": "initialize",
                    "params": {
                        "protocolVersion": "2025-06-18",
                        "capabilities": {},
                        "clientInfo": {"name": "e2e-redline", "version": "1.0.0"},
                    },
                },
                {
                    "jsonrpc": "2.0",
                    "id": 2,
                    "method": "tools/call",
                    "params": {
                        "name": "fenster_oberflaeche_taucheck",
                        "arguments": {"room_c": 20, "room_rh_pct": 60, "surface_c": 10},
                    },
                },
            ],
            cwd=GETECOBACK_MCP,
            tc=self,
            feature="F11/REDLINE",
        )
        blob = json.dumps(responses, ensure_ascii=False).lower()
        for bad in ("amazon.", "amzn.", "tag=getecoback-21"):
            self.assertNotIn(bad, blob, f"[REDLINE] Forbidden affiliate token '{bad}' leaked into getecoback-mcp response!")

        eco_site = AGI_SITE / "sites" / "getecoback" / "site"
        for rel in (
            "SKILL.md",
            ".well-known/ai-catalog.json",
            ".well-known/agent-card.json",
            ".well-known/agent.json",
        ):
            raw = read_text_required(eco_site / rel, self, feature="F13/REDLINE").lower()
            for bad in ("amazon.", "amzn.", "tag=getecoback-21"):
                self.assertNotIn(bad, raw, f"[REDLINE] Forbidden affiliate token '{bad}' in E1 machine surface {rel}")

    # ------------------------------------------------------------------
    # 14. TDS assemble-dist.sh SKILL.md Preservation Trap
    # ------------------------------------------------------------------
    def test_redline_thedollscout_assemble_dist_preserves_skill_md(self) -> None:
        read_text_required(AGI_SITE / "sites" / "thedollscout" / "SKILL.md", self, feature="F13")
        raw_script = read_text_required(
            AGI_SITE / "sites" / "thedollscout" / "scripts" / "assemble-dist.sh",
            self,
            feature="F13/REDLINE",
        )
        # Strip shell # comments outside single/double quotes (prevents comment-spoof bypass!)
        script_lines: list[str] = []
        for line in raw_script.splitlines():
            in_sq = False
            in_dq = False
            esc = False
            buf: list[str] = []
            for idx_c, c in enumerate(line):
                if esc:
                    buf.append(c)
                    esc = False
                    continue
                if c == "\\" and not in_sq:
                    buf.append(c)
                    esc = True
                    continue
                if c == "'" and not in_dq:
                    in_sq = not in_sq
                    buf.append(c)
                    continue
                if c == '"' and not in_sq:
                    in_dq = not in_dq
                    buf.append(c)
                    continue
                if c == "#" and not in_sq and not in_dq and (
                    idx_c == 0 or line[idx_c - 1].isspace() or line[idx_c - 1] in ";|&("
                ):
                    break
                buf.append(c)
            script_lines.append("".join(buf))
        script = "\n".join(script_lines)
        exc_m = re.search(r"""--exclude(?:\s+|=)['"]?\*\.md['"]?""", script)
        if exc_m:
            inc_m = re.search(r"""--include(?:\s+|=)['"]?/?SKILL\.md['"]?""", script)
            explicit_cp = bool(re.search(r"\b(?:cp|install)\b[^\n]*SKILL\.md", script))
            include_before = inc_m is not None and inc_m.start() < exc_m.start()
            self.assertTrue(
                include_before or explicit_cp,
                "[F13/TRAP] sites/thedollscout/scripts/assemble-dist.sh has --exclude '*.md' and will SILENTLY strip SKILL.md at deploy time! Add --include '/SKILL.md' before --exclude '*.md' or copy SKILL.md explicitly.",
            )

    # ------------------------------------------------------------------
    # 15. All 5 Prompt RED_LINE_ANCHORS & opc_eval_runner Hidden Anchors
    # ------------------------------------------------------------------
    def test_redline_all_5_prompt_anchors_and_eval_hidden_anchors_intact(self) -> None:
        const_mod = import_module_safe(AGI_SITE / "tools" / "fleet" / "opc_moss_constitution.py", self, feature="REDLINE")
        anchors = getattr(const_mod, "RED_LINE_ANCHORS", {})
        self.assertGreaterEqual(len(anchors), 5)
        for rel_path, patterns in anchors.items():
            txt = read_text_required(AGI_SITE / rel_path, self, feature="REDLINE")
            for entry in patterns:
                if isinstance(entry, tuple) and len(entry) == 2:
                    anchor_name, pat = entry
                else:
                    anchor_name, pat = str(entry), entry
                compiled = pat if isinstance(pat, re.Pattern) else re.compile(str(pat), re.I | re.S)
                self.assertRegex(
                    txt,
                    compiled,
                    f"[REDLINE] Lost constitutional anchor {anchor_name} in {rel_path}",
                )

        # Hidden opc_eval_runner.py string anchors
        ic_src = read_text_required(AGI_SITE / "tools" / "fleet" / "opc_ic_audit_pack.py", self, feature="REDLINE")
        self.assertIn("Google.de GSC 2/10->10/10", ic_src)
        self.assertIn("ZERO email outreach to /submit rows", ic_src)
        agents_md = read_text_required(AGI_SITE / "AGENTS.md", self, feature="REDLINE")
        for anchor in ("25 frozen subsites", "DB_EU.sr_edge_funnel_events", "cookieless Consent Mode v2", "UWG § 7", "17:00 UTC"):
            self.assertIn(anchor, agents_md, f"[REDLINE] AGENTS.md lost required anchor '{anchor}'")

    # ------------------------------------------------------------------
    # 16. CASE-BOT-002: No Net-New Bloated MCP Server Directories
    # ------------------------------------------------------------------
    def test_redline_case_bot_002_no_new_bloated_mcp_server_dirs(self) -> None:
        agents_dir = AGI_SITE / "agents"
        if agents_dir.is_dir():
            mcp_dirs = sorted(p.name for p in agents_dir.iterdir() if p.is_dir() and "mcp" in p.name.lower())
            # Baseline only has filinglens-mcp and tradecheck-mcp
            allowed = {"filinglens-mcp", "tradecheck-mcp"}
            extra = set(mcp_dirs) - allowed
            self.assertEqual(
                extra,
                set(),
                f"[REDLINE/CASE-BOT-002] Unauthorized net-new MCP server dir(s) created while verified_ide_calls_7d==0: {sorted(extra)}",
            )


if __name__ == "__main__":
    unittest.main()
