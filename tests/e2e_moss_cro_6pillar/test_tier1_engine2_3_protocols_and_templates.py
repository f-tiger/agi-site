"""Tier 1 Feature Coverage — Engine 2 & Engine 3 Protocol Surfaces, Agent Skills & n8n Templates (F09, F10, F11, F13).

Pure stdlib static parsers + offline zero-network stdio MCP JSON-RPC subprocess tests.
"""
from __future__ import annotations

import json
import re
import sys
import unittest
from pathlib import Path

_THIS_DIR = str(Path(__file__).resolve().parent)
if _THIS_DIR not in sys.path:
    sys.path.insert(0, _THIS_DIR)

from _helpers import (
    AGI_SITE,
    AGISCORECARD_MCP,
    GETECOBACK_MCP,
    SHOPIFY_WOO_DPP,
    SITEREADY_AI,
    SITEREADY_CLOUD,
    VERIFIED_AI_FREE_TIERS,
    discover_csv_files_recursive,
    parse_yaml_section_keys,
    read_bpj_scripts_corpus,
    read_bpj_source_or_dist,
    read_json_required,
    read_text_required,
    require_dir,
    require_file,
    run_python_script,
    run_stdio_mcp_rpc,
    scan_no_secrets_or_pii,
    strip_js_ts_comments,
    validate_csv_no_formula_injection,
    validate_dual_a2a_static,
    validate_n8n_template,
    validate_skill_md,
)


class TestTier1Engine2And3ProtocolsAndTemplates(unittest.TestCase):
    """Isolated happy-path coverage for Dual A2A cards, SKILL.md, n8n templates, MCP 1.0.1, E5 obs & PR packs."""

    # ------------------------------------------------------------------
    # F09 — SiteReady Dual A2A Cards & Zero-Auth GET /api/public/audit-json
    # ------------------------------------------------------------------
    def test_f09_siteready_dual_a2a_routes_and_zero_auth_get_audit_json(self) -> None:
        wk_dir = SITEREADY_CLOUD / "apps" / "web" / "src" / "app" / ".well-known"
        card_route = wk_dir / "agent-card.json" / "route.ts"
        alias_route = wk_dir / "agent.json" / "route.ts"
        card_src = strip_js_ts_comments(
            read_text_required(card_route, self, feature="F09", desc="SiteReady A2A agent-card.json route")
        )
        alias_src = strip_js_ts_comments(
            read_text_required(alias_route, self, feature="F09", desc="SiteReady A2A agent.json route")
        )

        for label, src in (("agent-card.json/route.ts", card_src), ("agent.json/route.ts", alias_src)):
            self.assertRegex(
                src,
                re.compile(r"export\s+(?:async\s+)?(?:function|const|\{[^}]*GET[^}]*\})\s*GET\b|export\s+\{\s*GET\s*\}\s+from"),
                f"[F09] {label} must export a GET handler",
            )
            self.assertNotIn("Set-Cookie", src, f"[F09] {label} must not set cookies")

        # Confirm BOTH routes either re-export GET from the other OR invoke the exact same named agent-card builder from the same @/lib module
        shared_reexport = bool(
            re.search(r"""export\s*\{[^}]*\bGET\b[^}]*\}\s*from\s*["'][^"']*agent-card\.json/route["']""", alias_src)
            or re.search(r"""export\s*\{[^}]*\bGET\b[^}]*\}\s*from\s*["'][^"']*agent\.json/route["']""", card_src)
        )

        def _named_lib_imports(src: str) -> dict[str, set[str]]:
            out: dict[str, set[str]] = {}
            for names_raw, mod_path in re.findall(
                r"""import\s*\{([^}]+)\}\s*from\s*["'](@/lib/[^"']+)["']""", src, re.S
            ):
                syms = {
                    tok.strip().split()[-1]
                    for tok in names_raw.split(",")
                    if tok.strip()
                }
                out.setdefault(mod_path, set()).update(syms)
            return out

        card_imps = _named_lib_imports(card_src)
        alias_imps = _named_lib_imports(alias_src)
        shared_invoked_builder = False
        for mod_path in set(card_imps) & set(alias_imps):
            for sym in card_imps[mod_path] & alias_imps[mod_path]:
                if re.search(rf"\b{re.escape(sym)}\s*\(", card_src) and re.search(rf"\b{re.escape(sym)}\s*\(", alias_src):
                    if (
                        any(k in sym.lower() for k in ("agent", "card"))
                        or any(k in mod_path.lower() for k in ("agent-card", "agent_card"))
                    ):
                        shared_invoked_builder = True
                        break
            if shared_invoked_builder:
                break

        self.assertTrue(
            shared_reexport or shared_invoked_builder,
            "[F09] agent-card.json/route.ts and agent.json/route.ts must either re-export GET from the other OR both invoke the exact same named agent-card builder function from a shared @/lib module",
        )

        # Zero-auth GET /api/public/audit-json (also inspect any local @/lib helper it delegates to)
        audit_route = SITEREADY_CLOUD / "apps" / "web" / "src" / "app" / "api" / "public" / "audit-json" / "route.ts"
        audit_src = strip_js_ts_comments(
            read_text_required(audit_route, self, feature="F09", desc="SiteReady GET /api/public/audit-json")
        )
        self.assertRegex(
            audit_src,
            re.compile(r"export\s+(?:async\s+)?(?:function|const)\s+GET\b"),
            "[F09] api/public/audit-json/route.ts must export GET",
        )
        audit_corpus = audit_src
        web_lib = SITEREADY_CLOUD / "apps" / "web" / "src" / "lib"
        for mod_rel in re.findall(r"""from\s+["']@/lib/([^"']+)["']""", audit_src):
            for ext in (".ts", ".tsx", "/index.ts"):
                cand = web_lib / f"{mod_rel}{ext}"
                if cand.is_file():
                    audit_corpus += "\n" + strip_js_ts_comments(cand.read_text(encoding="utf-8"))
        self.assertTrue(
            any(
                tok in audit_corpus
                for tok in (
                    "runSiteAudit",
                    "validateOutboundUrl",
                    "UrlGuardError",
                    "runCachedPublicDomainPreview",
                    "guardedFetchHtml",
                    "normalizeTargetUrl",
                    "assertSafeOutboundUrl",
                )
            ),
            "[F09] api/public/audit-json/route.ts (or its imported @/lib helper) must enforce SSRF-guarded site audit",
        )
        self.assertNotRegex(
            audit_src,
            re.compile(r"401|Unauthorized|requireAuth|x-api-key", re.I),
            "[F09] api/public/audit-json/route.ts must be zero-auth public GET",
        )

    # ------------------------------------------------------------------
    # F13 — Dual A2A Cards Across All 5 agi-site Active Hosts
    # ------------------------------------------------------------------
    def test_f13_agi_site_dual_a2a_cards_identical_across_all_5_hosts(self) -> None:
        static_hosts = (
            ("E1", AGI_SITE / "sites" / "getecoback" / "site" / ".well-known", "getecoback.com", True),
            ("E3", AGI_SITE / "sites" / "thedollscout" / ".well-known", "thedollscout.com", False),
            ("E4", AGI_SITE / "sites" / "buysomething" / "site" / ".well-known", "source.agiscorecard.com", False),
            ("F0", AGI_SITE / "sites" / "agiscorecard" / ".well-known", "agiscorecard.com", False),
        )
        for engine, wk_dir, host, forbid_aff in static_hosts:
            validate_dual_a2a_static(
                wk_dir / "agent-card.json",
                wk_dir / "agent.json",
                self,
                expected_host=host,
                feature=f"F13-{engine}",
                forbid_affiliate=forbid_aff,
            )

        # E5 baipiaoji: either static source/dist files OR build.mjs emits both identically
        card_p, card_raw = read_bpj_source_or_dist(".well-known/agent-card.json")
        alias_p, alias_raw = read_bpj_source_or_dist(".well-known/agent.json")
        if card_p is not None and alias_p is not None:
            validate_dual_a2a_static(card_p, alias_p, self, expected_host="baipiaoji.com", feature="F13-E5")
        else:
            corpus = read_bpj_scripts_corpus(strip_comments=True)
            self.assertTrue(
                "agent-card.json" in corpus and "agent.json" in corpus and "baipiaoji.com" in corpus,
                "[F13-E5] Missing Dual A2A files at sites/baipiaoji/.well-known/{agent-card.json,agent.json} (and not emitted by scripts/*.mjs)",
            )

    # ------------------------------------------------------------------
    # F10 & F13 — SKILL.md Open-Standard Packs Across Fleet Engines
    # ------------------------------------------------------------------
    def test_f10_f13_skill_md_frontmatter_and_endpoints_across_engines(self) -> None:
        skills_matrix = (
            ("F10", SITEREADY_AI / "skills" / "eu-battery-dpp-2027" / "SKILL.md", ("2027-02-18", "2023/1542"), False),
            ("F10", SITEREADY_AI / "skills" / "siteready-audit" / "SKILL.md", ("siteready.agiscorecard.com",), False),
            ("F13-E1", AGI_SITE / "sites" / "getecoback" / "site" / "SKILL.md", ("getecoback.com",), True),
            ("F13-E3", AGI_SITE / "sites" / "thedollscout" / "SKILL.md", ("thedollscout.com",), False),
            ("F13-E4", AGI_SITE / "sites" / "buysomething" / "site" / "SKILL.md", ("source.agiscorecard.com",), False),
            ("F13-F0", AGI_SITE / "sites" / "agiscorecard" / "SKILL.md", ("agiscorecard.com",), False),
            ("F11", AGISCORECARD_MCP / "skills" / "agi-scorecard" / "SKILL.md", ("agiscorecard.com",), False),
            ("F11", GETECOBACK_MCP / "skills" / "ecoback-raumklima" / "SKILL.md", ("getecoback.com",), True),
            ("F11", VERIFIED_AI_FREE_TIERS / "skills" / "ai-free-tiers" / "SKILL.md", ("baipiaoji.com",), False),
        )
        for feat, path, tokens, forbid_aff in skills_matrix:
            validate_skill_md(path, self, feature=feat, expected_tokens=tokens, forbid_affiliate=forbid_aff)

    # ------------------------------------------------------------------
    # F10 — siteready-ai Marketplace Action, PR Bot, n8n Templates & npm Pack
    # ------------------------------------------------------------------
    def test_f10_siteready_ai_action_pr_bot_npm_packages_and_cross_link(self) -> None:
        action_txt = read_text_required(SITEREADY_AI / "action.yml", self, feature="F10", desc="GitHub Marketplace action.yml")
        inputs = parse_yaml_section_keys(action_txt, "inputs")
        outputs = parse_yaml_section_keys(action_txt, "outputs")
        self.assertIn("post_pr_comment", inputs, "[F10] action.yml missing input 'post_pr_comment'")
        self.assertIn("badge_markdown", outputs, "[F10] action.yml missing output 'badge_markdown'")
        require_file(SITEREADY_AI / "dist" / "action" / "index.mjs", self, feature="F10", desc="pre-built action bundle")

        example_wf = read_text_required(
            SITEREADY_AI / ".github" / "workflows" / "example-pr-gate.yml",
            self,
            feature="F10",
            desc="sticky PR-comment bot example workflow",
        )
        self.assertIn("post_pr_comment", example_wf, "[F10] example-pr-gate.yml must enable post_pr_comment")
        self.assertRegex(
            example_wf,
            re.compile(r"pull-requests\s*:\s*write", re.I),
            "[F10] example-pr-gate.yml must grant pull-requests: write for sticky PR comments",
        )

        # Workspace publishable npm packages (root package.json is intentionally private: true)
        for pkg_rel, expected_name in (
            ("packages/core-audit", "@siteready/core-audit"),
            ("packages/eu-battery-dpp", "@siteready/eu-battery-dpp"),
            ("packages/mcp-server", "@siteready/mcp-server"),
        ):
            pkg = read_json_required(SITEREADY_AI / pkg_rel / "package.json", self, feature="F10")
            self.assertEqual(pkg.get("name"), expected_name)
            self.assertEqual(
                (pkg.get("publishConfig") or {}).get("access"),
                "public",
                f"[F10] {pkg_rel}/package.json must set publishConfig.access == 'public'",
            )
            self.assertTrue(pkg.get("bin"), f"[F10] {pkg_rel}/package.json missing CLI 'bin'")
            for bin_target in (pkg.get("bin") or {}).values():
                require_file(SITEREADY_AI / pkg_rel / bin_target, self, feature="F10", desc=f"{expected_name} built bin")

        readme = read_text_required(SITEREADY_AI / "README.md", self, feature="F10")
        self.assertIn(
            "shopify-woocommerce-eu-battery-dpp",
            readme,
            "[F10] siteready-ai/README.md must cross-link shopify-woocommerce-eu-battery-dpp",
        )
        require_file(SHOPIFY_WOO_DPP / "README.md", self, feature="F10")

    def test_f10_siteready_ai_n8n_workflow_templates_valid(self) -> None:
        for fname in (
            "competitor-llms-wcag-drift-monitor.json",
            "eu-battery-dpp-bom-validator.json",
        ):
            validate_n8n_template(
                SITEREADY_AI / "templates" / "n8n" / fname,
                self,
                feature="F10",
                expected_host_tokens=("siteready.agiscorecard.com", "raw.githubusercontent.com/f-tiger/siteready-ai"),
            )

    # ------------------------------------------------------------------
    # F11 — Companion MCP 1.0.1 Sync, Interactive URL, CSV & n8n Templates
    # ------------------------------------------------------------------
    def test_f11_agiscorecard_mcp_version_1_0_1_sync_stdio_and_n8n(self) -> None:
        srv = read_json_required(AGISCORECARD_MCP / "server.json", self, feature="F11")
        pkg = read_json_required(AGISCORECARD_MCP / "package.json", self, feature="F11")
        self.assertEqual(
            srv.get("version"),
            "1.0.2",
            f"[F11] agiscorecard-mcp/server.json version drift: expected '1.0.2', got {srv.get('version')!r}",
        )
        self.assertEqual(
            pkg.get("version"),
            "1.0.2",
            f"[F11] agiscorecard-mcp/package.json version drift: expected '1.0.2', got {pkg.get('version')!r}",
        )

        # Offline zero-dep stdio JSON-RPC initialize check
        responses = run_stdio_mcp_rpc(
            ["node", "mcp-stdio.mjs"],
            [
                {
                    "jsonrpc": "2.0",
                    "id": 1,
                    "method": "initialize",
                    "params": {
                        "protocolVersion": "2025-06-18",
                        "capabilities": {},
                        "clientInfo": {"name": "e2e-test", "version": "1.0.0"},
                    },
                }
            ],
            cwd=AGISCORECARD_MCP,
            tc=self,
            feature="F11",
        )
        info = ((responses.get(1) or {}).get("result") or {}).get("serverInfo") or {}
        self.assertEqual(
            info.get("version"),
            "1.0.2",
            f"[F11] agiscorecard-mcp stdio serverInfo.version must be '1.0.2', got {info!r}",
        )

        validate_n8n_template(
            AGISCORECARD_MCP / "templates" / "n8n" / "agi-milestone-watcher.json",
            self,
            feature="F11",
            expected_host_tokens=("agiscorecard.com",),
        )

    def test_f11_getecoback_mcp_interactive_url_stdio_and_n8n(self) -> None:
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
                        "clientInfo": {"name": "e2e-test", "version": "1.0.0"},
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
            feature="F11",
        )
        res = (responses.get(2) or {}).get("result") or {}
        self.assertFalse(res.get("isError"), f"[F11] getecoback-mcp fenster_oberflaeche_taucheck errored: {res}")
        sc = res.get("structuredContent") or {}
        interactive_url = str(sc.get("interactive_url") or "")
        self.assertRegex(
            interactive_url,
            r"^https://getecoback\.com/.*utm_source=mcp",
            f"[F11] getecoback-mcp must return canonical interactive_url with utm_source=mcp, got {interactive_url!r}",
        )

        validate_n8n_template(
            GETECOBACK_MCP / "templates" / "n8n" / "de-dewpoint-mold-alert.json",
            self,
            feature="F11",
            expected_host_tokens=("getecoback.com",),
        )

    def test_f11_verified_ai_free_tiers_csv_badges_deep_link_and_n8n(self) -> None:
        csv_files = discover_csv_files_recursive(VERIFIED_AI_FREE_TIERS)
        self.assertTrue(
            csv_files,
            f"[F11] verified-ai-free-tiers missing CC-BY-4.0 CSV dataset export anywhere under {VERIFIED_AI_FREE_TIERS}",
        )
        rows = validate_csv_no_formula_injection(csv_files[0], self, feature="F11", min_rows=100)
        self.assertGreaterEqual(len(rows), 100)

        readme = read_text_required(VERIFIED_AI_FREE_TIERS / "README.md", self, feature="F11")
        self.assertIn(
            "/en/video-quota-planner",
            readme,
            "[F11] verified-ai-free-tiers/README.md missing /en/video-quota-planner deep link",
        )
        self.assertIn(
            "badge",
            readme.lower(),
            "[F11] verified-ai-free-tiers/README.md missing Verified badge section",
        )

        validate_n8n_template(
            VERIFIED_AI_FREE_TIERS / "templates" / "n8n" / "ai-free-quota-shrinkflation-slack-alert.json",
            self,
            feature="F11",
            expected_host_tokens=("baipiaoji.com", "raw.githubusercontent.com/f-tiger/verified-ai-free-tiers"),
        )

    # ------------------------------------------------------------------
    # F13 — E4/E5 llms.txt + E5 MCP Observability + Awesome-List PR Packs
    # ------------------------------------------------------------------
    def test_f13_e4_and_e5_llms_txt_full_and_for_agents_md(self) -> None:
        # E4 BuySomething / SourceRadar
        e4_dir = AGI_SITE / "sites" / "buysomething" / "site"
        for fname in ("llms.txt", "llms-full.txt", "for-agents.md"):
            raw = read_text_required(e4_dir / fname, self, feature="F13-E4", desc=f"E4 {fname}")
            self.assertIn("source.agiscorecard.com", raw, f"[F13-E4] {fname} must reference source.agiscorecard.com")
            self.assertNotIn("## Optional", raw, f"[F13-E4] {fname} must obey llms.txt v2.1 (zero deprecated ## Optional)")

        # E5 BaiPiaoJi: root llms.txt & llms-full.txt (source/dist OR emitted by build.mjs)
        for fname in ("llms.txt", "llms-full.txt"):
            fpath, raw = read_bpj_source_or_dist(fname)
            if raw is not None:
                self.assertIn("baipiaoji.com", raw, f"[F13-E5] {fpath} must reference baipiaoji.com")
                self.assertNotIn("## Optional", raw, f"[F13-E5] {fpath} must not include deprecated ## Optional")
            else:
                corpus = read_bpj_scripts_corpus(strip_comments=True)
                self.assertIn(
                    fname,
                    corpus,
                    f"[F13-E5] sites/baipiaoji missing {fname} in source and scripts/*.mjs",
                )

    def test_f13_e5_mcp_observability_exposed_and_mcp_usage_selftest(self) -> None:
        mcp_usage = AGI_SITE / "tools" / "fleet" / "mcp_usage.py"
        src = read_text_required(mcp_usage, self, feature="F13-E5", desc="tools/fleet/mcp_usage.py")
        # Confirm baipiaoji is no longer hardcoded shape: "none" / exposed: False
        self.assertNotRegex(
            src,
            re.compile(r'["\']baipiaoji["\'][\s\S]{0,180}["\']shape["\']\s*:\s*["\']none["\']'),
            "[F13-E5] tools/fleet/mcp_usage.py still marks baipiaoji observability shape as 'none'",
        )
        run_python_script(mcp_usage, ["--selftest"], tc=self, feature="F13-E5")

        # Confirm sites/baipiaoji/functions/api/mcp* exposes privacy-preserving observability aggregate
        api_dir = AGI_SITE / "sites" / "baipiaoji" / "functions" / "api"
        mcp_files = sorted(api_dir.glob("mcp*"))
        self.assertTrue(mcp_files, "[F13-E5] sites/baipiaoji/functions/api/mcp* files missing")
        combined_mcp = "\n".join(p.read_text(encoding="utf-8") for p in mcp_files if p.is_file())
        self.assertRegex(
            combined_mcp,
            re.compile(r"usage|observability|aggregate|calls|tool_calls|mcp_calls", re.I),
            "[F13-E5] baipiaoji /api/mcp must expose privacy-preserving aggregate observability",
        )

    def test_f13_awesome_list_pr_packs_readonly_exist(self) -> None:
        packs_dir = require_dir(
            AGI_SITE / "docs" / "awesome-list-pr-packs",
            self,
            feature="F13",
            desc="read-only human-review Awesome-List PR packs",
        )
        md_files = sorted(packs_dir.glob("*.md"))
        self.assertGreaterEqual(
            len(md_files),
            1,
            "[F13] docs/awesome-list-pr-packs/ must contain >=1 curated read-only PR pack markdown file",
        )
        for fpath in md_files:
            body = fpath.read_text(encoding="utf-8")
            self.assertGreaterEqual(len(body.strip()), 150, f"[F13] PR pack {fpath.name} unexpectedly short")
            self.assertIn("https://", body, f"[F13] PR pack {fpath.name} must cite live URLs")
            scan_no_secrets_or_pii(body, self, feature="F13", context=str(fpath))


if __name__ == "__main__":
    unittest.main()
