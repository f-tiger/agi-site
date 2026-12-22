"""Tier 1 Feature Coverage — Governance, Casebook, Charter, Ratchets, 6-Host IndexSync & Day-0 Pipes (F04-F07, F09, F12).

Strictly read-only against all live repositories; casebook Markdown rendering check runs in TemporaryDirectory.
"""
from __future__ import annotations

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
    ACTIVE_6_HOSTS,
    AGI_SITE,
    EXPECTED_INDEXNOW_KEYS,
    FROZEN_SUBSITE_HOSTS,
    IND_XAI_IDS,
    OPS_ENGINE_IDS,
    SITEREADY_CLOUD,
    import_module_safe,
    parse_json_stdout,
    read_json_required,
    read_text_required,
    require_file,
    run_cmd,
    run_python_script,
    strip_js_ts_comments,
)


class TestTier1GovernanceCasebookAndPipes(unittest.TestCase):
    """Isolated happy-path coverage for F04, F05, F06, F07, F09 (IndexSync/403/Radar) and F12."""

    # ------------------------------------------------------------------
    # F05 — Verified 2025-2026 AI-Era Casebook Expansion (IND-XAI-001..006)
    # ------------------------------------------------------------------
    def test_f05_casebook_ind_xai_001_to_006_verified_and_dynamic_markdown_counts(self) -> None:
        index_doc = read_json_required(
            AGI_SITE / "data" / "opc-eval" / "cases" / "index.json",
            self,
            feature="F05",
        )
        cases = index_doc.get("cases") or []
        by_id = {c.get("case_id"): c for c in cases if isinstance(c, dict)}

        # Load valid 40 eval_ids from tri-cameral-eval.jsonl
        suite_path = AGI_SITE / "data" / "opc-eval" / "benchmarks" / "tri-cameral-eval.jsonl"
        eval_ids = {
            json.loads(ln)["eval_id"]
            for ln in read_text_required(suite_path, self, feature="F05").splitlines()
            if ln.strip()
        }

        for cid in IND_XAI_IDS:
            self.assertIn(cid, by_id, f"[F05] Missing verified 2025-2026 AI-era case '{cid}' in cases/index.json")
            c = by_id[cid]
            self.assertEqual(c.get("track"), "industry", f"[F05] {cid} must have track == 'industry'")
            sources = c.get("verified_sources") or []
            self.assertTrue(
                any(str(u).startswith("https://") for u in sources),
                f"[F05] {cid} must cite >=1 primary https:// URL in verified_sources",
            )
            linked = c.get("linked_eval_ids") or []
            self.assertTrue(linked, f"[F05] {cid} must link >=1 existing eval_id")
            for eid in linked:
                self.assertIn(eid, eval_ids, f"[F05] {cid} linked_eval_id '{eid}' not in tri-cameral-eval.jsonl")

        run_python_script(AGI_SITE / "tools" / "fleet" / "opc_casebook.py", ["--selftest"], tc=self, feature="F05")

        # Verify dynamic markdown counts in a TemporaryDirectory (never mutate live docs/opc-casebook/)
        cb_mod = import_module_safe(AGI_SITE / "tools" / "fleet" / "opc_casebook.py", self, feature="F05")
        with tempfile.TemporaryDirectory() as tmp:
            cb_mod.render_all_markdown(index_doc, out_dir=Path(tmp))
            readme_md = (Path(tmp) / "README.md").read_text(encoding="utf-8")
            ind_count = sum(1 for c in cases if c.get("track") == "industry")
            intl_count = sum(1 for c in cases if c.get("track") == "internal")
            self.assertIn(
                f"({ind_count} Cases",
                readme_md,
                f"[F05] opc_casebook.py still hardcodes industry count instead of dynamic '({ind_count} Cases'",
            )
            self.assertIn(
                f"({intl_count} Cases",
                readme_md,
                f"[F05] opc_casebook.py still hardcodes internal count instead of dynamic '({intl_count} Cases'",
            )

    def test_f05_industry_targets_contains_ai_era_asymmetric_benchmarks(self) -> None:
        doc = read_json_required(
            AGI_SITE / "data" / "opc-eval" / "benchmarks" / "industry-targets.json",
            self,
            feature="F05",
        )
        self.assertIn(
            "ai_era_asymmetric_benchmarks",
            doc,
            "[F05] industry-targets.json missing additive 'ai_era_asymmetric_benchmarks' section",
        )
        self.assertIn("engines", doc, "[F05] industry-targets.json must preserve legacy 'engines' section")
        self.assertIn(
            "agent_operating_benchmarks",
            doc,
            "[F05] industry-targets.json must preserve 'agent_operating_benchmarks'",
        )

    # ------------------------------------------------------------------
    # F06 — Chairman 2026-12-22 Dual-Cadence 10-Engine Charter & 4-House Prompts
    # ------------------------------------------------------------------
    def test_f06_charter_has_cro_coo_kpi_contract_and_passes_constitution_validation(self) -> None:
        charter = read_json_required(AGI_SITE / "data" / "opc-moss-charter.json", self, feature="F06")
        contract = charter.get("cro_coo_kpi_contract")
        self.assertIsInstance(
            contract,
            dict,
            "[F06] data/opc-moss-charter.json missing 'cro_coo_kpi_contract' block",
        )
        blob = json.dumps(contract, ensure_ascii=False)
        for eng_id in OPS_ENGINE_IDS:
            self.assertIn(eng_id, blob, f"[F06] cro_coo_kpi_contract missing '{eng_id}'")
        proc = run_python_script(
            AGI_SITE / "tools" / "fleet" / "opc_moss_constitution.py",
            ["--validate-charter", "data/opc-moss-charter.json"],
            tc=self,
            feature="F06",
        )
        res = parse_json_stdout(proc, self, feature="F06", context="--validate-charter")
        self.assertTrue(res.get("valid"), f"[F06] Charter failed constitution validation: {res}")

    def test_f06_four_house_prompts_and_agents_md_embed_10_engine_dual_cadence(self) -> None:
        docs_to_check = (
            AGI_SITE / "AGENTS.md",
            AGI_SITE / "docs" / "opc-moss-ceo-automation.md",
            AGI_SITE / "docs" / "opc-rainmaker-automation.md",
            AGI_SITE / "docs" / "opc-ic-supervisor-automation.md",
            AGI_SITE / "docs" / "opc-daily-automation.md",
            AGI_SITE / ".agents" / "product-marketing.md",
            AGI_SITE / ".agents" / "skills" / "rsi-ceo-orchestrator" / "SKILL.md",
        )
        for fpath in docs_to_check:
            txt = read_text_required(fpath, self, feature="F06", desc=str(fpath.name))
            self.assertTrue(
                "opc-cro-coo-scorecard" in txt
                or "opc_cro_coo_scorecard" in txt
                or "ENG_01" in txt
                or "Ship Loudly" in txt,
                f"[F06] {fpath.relative_to(AGI_SITE)} not yet updated with 10-Engine / Ship Loudly / CRO-COO Scorecard mandate",
            )

    # ------------------------------------------------------------------
    # F07 — Monotonic Hard Ratchets (RATCHET-053+) & Shipper Conflict Paths
    # ------------------------------------------------------------------
    def test_f07_monotonic_ratchets_53_plus_and_rsi_stress_test_passes(self) -> None:
        ratchet_doc = read_json_required(
            AGI_SITE / "data" / "rsi-company" / "rsi-eval-ratchet.json",
            self,
            feature="F07",
        )
        rules = ratchet_doc.get("rules") or ratchet_doc.get("ratchets") or []
        self.assertGreaterEqual(
            len(rules),
            53,
            f"[F07] data/rsi-company/rsi-eval-ratchet.json must have >=53 monotonic rules (RATCHET-053+), got {len(rules)}",
        )
        ids = {r.get("rule_id") or r.get("id") or r.get("ratchet_id") for r in rules if isinstance(r, dict)}
        self.assertIn("RATCHET-053", ids, "[F07] RATCHET-053 missing from rsi-eval-ratchet.json")
        self.assertIn("RATCHET-044", ids, "[F07] Legacy RATCHET-044 (fenster-beschlagen-aussen) must be preserved")

        proc = run_python_script(
            AGI_SITE / "tools" / "fleet" / "opc_rsi_evolution.py",
            ["--stress-test-rsi"],
            tc=self,
            feature="F07",
        )
        res = parse_json_stdout(proc, self, feature="F07", context="--stress-test-rsi")
        self.assertTrue(res.get("stress_test_ok"), f"[F07] RSI stress test failed: {res}")

    def test_f07_opc_git_ship_registers_all_4_scorecard_and_ledger_conflict_paths(self) -> None:
        ship_mod = import_module_safe(AGI_SITE / "tools" / "fleet" / "opc_git_ship.py", self, feature="F07")
        paths = set(getattr(ship_mod, "AUTO_REGENERABLE_CONFLICT_PATHS", ()))
        for req_path in (
            "data/opc-cro-coo-scorecard.json",
            "docs/opc-cro-coo-scorecard.md",
            "data/opc-experiment-ledger.jsonl",
            "docs/opc-experiment-ledger.md",
        ):
            self.assertIn(
                req_path,
                paths,
                f"[F07] opc_git_ship.py AUTO_REGENERABLE_CONFLICT_PATHS missing '{req_path}'",
            )
        run_python_script(AGI_SITE / "tools" / "fleet" / "opc_git_ship.py", ["--selftest"], tc=self, feature="F07")

    # ------------------------------------------------------------------
    # F04 — Expanded 8-Agent RSI Org Registry & PAIN-OPS-ENG* Mining
    # ------------------------------------------------------------------
    def test_f04_rsi_org_registry_expanded_to_8_agents_and_pain_miner_selftest(self) -> None:
        org = read_json_required(AGI_SITE / "data" / "rsi-company" / "org-registry.json", self, feature="F04")
        agents = org.get("agents") or []
        agent_ids = {a.get("agent_id") for a in agents if isinstance(a, dict)}
        self.assertGreaterEqual(len(agents), 8, f"[F04] org-registry.json must expand 6->8 agents, got {len(agents)}")
        self.assertIn(
            "ops-ai-distribution-atomizer",
            agent_ids,
            "[F04] org-registry.json missing specialist 'ops-ai-distribution-atomizer'",
        )
        self.assertIn(
            "ops-revenue-lifecycle-conversion",
            agent_ids,
            "[F04] org-registry.json missing specialist 'ops-revenue-lifecycle-conversion'",
        )
        self.assertLessEqual(
            int(org.get("max_active_subagents_per_cycle") or 99),
            3,
            "[F04] org-registry.json must preserve max_active_subagents_per_cycle <= 3",
        )

        pm_src = read_text_required(AGI_SITE / "tools" / "fleet" / "opc_rsi_pain_miner.py", self, feature="F04")
        self.assertIn("PAIN-OPS-ENG", pm_src, "[F04] opc_rsi_pain_miner.py must mine PAIN-OPS-ENG01..10 gaps")
        run_python_script(AGI_SITE / "tools" / "fleet" / "opc_rsi_pain_miner.py", ["--selftest"], tc=self, feature="F04")
        run_python_script(AGI_SITE / "tools" / "fleet" / "opc_rsi_org_factory.py", ["--selftest"], tc=self, feature="F04")

    # ------------------------------------------------------------------
    # F09 — SiteReady 6-Host Fleet Index Sync, HTTP 403 Fix & Zero-429 Radar
    # ------------------------------------------------------------------
    def test_f09_siteready_6_host_fleet_index_sync_dry_run_exact_active_hosts(self) -> None:
        script = SITEREADY_CLOUD / "tools" / "seo" / "post-deploy-fleet-index-sync.mjs"
        require_file(script, self, feature="F09", desc="post-deploy-fleet-index-sync.mjs")
        proc = run_cmd(["node", str(script), "--dry-run"], cwd=SITEREADY_CLOUD, timeout=20)
        self.assertEqual(proc.returncode, 0, f"[F09] index-sync --dry-run failed:\n{proc.stderr}")
        doc = parse_json_stdout(proc, self, feature="F09", context="post-deploy-fleet-index-sync --dry-run")
        domains = doc.get("domains") or []
        hosts = [d.get("host") for d in domains if isinstance(d, dict)]
        self.assertEqual(
            set(hosts),
            set(ACTIVE_6_HOSTS),
            f"[F09] post-deploy-fleet-index-sync.mjs must cover ALL 6 active hosts {ACTIVE_6_HOSTS}, got {hosts}",
        )
        for d in domains:
            host = d["host"]
            key = str(d.get("indexNowKey") or "")
            self.assertEqual(
                key,
                EXPECTED_INDEXNOW_KEYS[host],
                f"[F09] IndexNow key mismatch for {host}: got {key!r}, expected {EXPECTED_INDEXNOW_KEYS[host]!r}",
            )
            for frozen in FROZEN_SUBSITE_HOSTS:
                self.assertNotIn(frozen, host, f"[F09] Frozen subsite '{frozen}' leaked into index sync!")

    def test_f09_siteready_autonomous_growth_403_fix_and_zero_429_radar(self) -> None:
        wf = read_text_required(
            SITEREADY_CLOUD / ".github" / "workflows" / "autonomous-growth.yml",
            self,
            feature="F09",
        )
        runner = read_text_required(
            SITEREADY_CLOUD / "scripts" / "run-autonomous-growth.mjs",
            self,
            feature="F09",
        )
        combined = wf + "\n" + runner
        self.assertTrue(
            "FleetAnalyticsProbe" in combined
            or "X-SiteReady-Preflight" in combined
            or "SITEREADY_SELF_AUDIT" in combined
            or "userAgent" in runner,
            "[F09] autonomous-growth.yml / run-autonomous-growth.mjs must fix Cloudflare WAF HTTP 403 self-audit UA/header",
        )

        radar = read_text_required(
            SITEREADY_CLOUD / "tools" / "gtm" / "scan-community-intent.mjs",
            self,
            feature="F09",
        )
        for endpoint in ("api.github.com", "api.stackexchange.com", "eur-lex.europa.eu"):
            self.assertIn(
                endpoint,
                radar.lower(),
                f"[F09] scan-community-intent.mjs must add zero-429 public source '{endpoint}'",
            )
        proc = run_cmd(
            ["node", "tools/gtm/scan-community-intent.mjs", "--dry-run"],
            cwd=SITEREADY_CLOUD,
            timeout=20,
        )
        self.assertEqual(proc.returncode, 0, f"[F09] scan-community-intent --dry-run failed:\n{proc.stderr}")
        out = parse_json_stdout(proc, self, feature="F09", context="scan-community-intent --dry-run")
        self.assertTrue(out.get("ok"), f"[F09] scan-community-intent --dry-run ok != true: {out}")

    # ------------------------------------------------------------------
    # F12 — agi-site Day-0 Pipes, Analytics Registry Drift & D1 Budget
    # ------------------------------------------------------------------
    def test_f12_agi_site_day0_workflows_and_analytics_registry_siteready_fix(self) -> None:
        # 1. agi-paper-ledger.yml uses opc_git_ship.py
        paper_wf = read_text_required(AGI_SITE / ".github" / "workflows" / "agi-paper-ledger.yml", self, feature="F12")
        self.assertIn(
            "opc_git_ship.py",
            paper_wf,
            "[F12] agi-paper-ledger.yml must replace bare git push with opc_git_ship.py",
        )

        # 2. siteready-mcp-publish.yml disables stale push trigger on tools/siteready-sync/server.json
        mcp_pub = read_text_required(
            AGI_SITE / ".github" / "workflows" / "siteready-mcp-publish.yml",
            self,
            feature="F12",
        )
        uncommented = "\n".join(
            ln for ln in mcp_pub.splitlines() if not ln.lstrip().startswith("#")
        )
        self.assertNotRegex(
            uncommented,
            re.compile(r"^\s*push:\s*$", re.M),
            "[F12] siteready-mcp-publish.yml must disable stale 'push:' trigger",
        )

        # 3. sync-external-fleet.yml repaired (no broken siteready-ai @siteready/web deploy)
        sync_wf = read_text_required(AGI_SITE / ".github" / "workflows" / "sync-external-fleet.yml", self, feature="F12")
        self.assertFalse(
            "siteready-ai.git" in sync_wf and "--filter @siteready/web" in sync_wf,
            "[F12] sync-external-fleet.yml still clones siteready-ai to deploy @siteready/web (lives in siteready-cloud-private)",
        )

        # 4. agi-indexnow.yml & tools/indexnow-subdomains.mjs strip web3-studio & frozen hosts
        agi_idx = read_text_required(AGI_SITE / ".github" / "workflows" / "agi-indexnow.yml", self, feature="F13/F12")
        self.assertNotIn("web3-studio", agi_idx, "[F13] agi-indexnow.yml must strip frozen web3-studio")
        sub_idx = read_text_required(AGI_SITE / "tools" / "indexnow-subdomains.mjs", self, feature="F13/F12")
        for frozen in ("play.agiscorecard.com", "goldrush.agiscorecard.com", "35.agiscorecard.com", "fanzha.agiscorecard.com"):
            self.assertNotIn(frozen, sub_idx, f"[F13] tools/indexnow-subdomains.mjs still submits frozen host {frozen}")

        # 5. bpj-indexnow-backfill.yml adds schedule:
        bpj_idx = read_text_required(AGI_SITE / ".github" / "workflows" / "bpj-indexnow-backfill.yml", self, feature="F13")
        self.assertRegex(
            bpj_idx,
            re.compile(r"^\s*schedule:\s*$", re.M),
            "[F13] bpj-indexnow-backfill.yml must add a cron 'schedule:' trigger",
        )

        # 6. registry.json external siteready root & new publicRoutes
        reg = read_json_required(AGI_SITE / "tools" / "fleet-analytics" / "registry.json", self, feature="F12")
        sr = reg.get("siteready") or {}
        self.assertTrue(sr.get("external"), "[F12] registry.json['siteready'] must remain external: true")
        self.assertEqual(
            sr.get("root"),
            "../siteready-cloud-private/apps/web",
            f"[F12] registry.json['siteready'].root must point to '../siteready-cloud-private/apps/web', got {sr.get('root')!r}",
        )
        pub_routes = set(sr.get("publicRoutes") or [])
        self.assertIn("/woocommerce-ai-shopping-rescue", pub_routes, "[F12] siteready publicRoutes missing /woocommerce-ai-shopping-rescue")
        self.assertIn("/vs/profound", pub_routes, "[F12] siteready publicRoutes missing /vs/profound")

    def test_f12_d1_budget_read_reduction_agiscorecard_and_thedollscout(self) -> None:
        proc = run_cmd(
            ["node", "--test", "sites/agiscorecard/tools/test_analytics_d1.mjs"],
            cwd=AGI_SITE,
            timeout=20,
        )
        self.assertEqual(
            proc.returncode,
            0,
            f"[F12] sites/agiscorecard/tools/test_analytics_d1.mjs failed:\n{proc.stdout}\n{proc.stderr}",
        )
        # Verify concrete edge-cache / Cache-Control / bounded-read mechanisms (comment-stripped!)
        agi_worker = strip_js_ts_comments(
            read_text_required(
                AGI_SITE / "sites" / "agiscorecard" / "tools" / "analytics-worker" / "index.js",
                self,
                feature="F12",
            )
        )
        agi_cache = strip_js_ts_comments(
            read_text_required(
                AGI_SITE / "sites" / "agiscorecard" / "tools" / "analytics-worker" / "aggregate-cache.js",
                self,
                feature="F12",
            )
        )
        agi_fn_dir = AGI_SITE / "sites" / "agiscorecard" / "functions"
        agi_extra = "\n".join(
            strip_js_ts_comments(p.read_text(encoding="utf-8"))
            for p in sorted(agi_fn_dir.rglob("*.js"))
        ) if agi_fn_dir.is_dir() else ""
        agi_code = agi_worker + "\n" + agi_cache + "\n" + agi_extra

        tds_cache = strip_js_ts_comments(
            read_text_required(
                AGI_SITE / "sites" / "thedollscout" / "lib" / "aggregate-cache.js",
                self,
                feature="F12",
            )
        )
        tds_api_dir = AGI_SITE / "sites" / "thedollscout" / "functions" / "api"
        tds_api_code = "\n".join(
            strip_js_ts_comments(p.read_text(encoding="utf-8"))
            for p in sorted(tds_api_dir.glob("*.js"))
        ) if tds_api_dir.is_dir() else ""
        tds_code = tds_cache + "\n" + tds_api_code

        for label, code, wrapper in (
            ("agiscorecard-events", agi_code, "aggregateCache("),
            ("dollscout-events", tds_code, "cachedAggregate("),
        ):
            self.assertRegex(
                code,
                re.compile(r"\bcaches\??\.default\b"),
                f"[F12] {label} must use Cloudflare Edge Cache API (caches.default / caches?.default) in executable code",
            )
            self.assertRegex(
                code,
                re.compile(r"cache-control[^\n]*(?:s-maxage|max-age)|(?:s-maxage|max-age)=\s*(?:\$\{|\d+)", re.I),
                f"[F12] {label} must set explicit HTTP Cache-Control max-age/s-maxage TTL headers",
            )
            self.assertRegex(
                code,
                re.compile(r"\bLIMIT\s+\d+\b|read[_-]?cap|MAX_ROWS", re.I),
                f"[F12] {label} must bound D1 scan volume via explicit SQL LIMIT / read-cap",
            )
            self.assertIn(
                wrapper,
                code,
                f"[F12] {label} must wire '{wrapper}' on D1 read endpoints",
            )


if __name__ == "__main__":
    unittest.main()
