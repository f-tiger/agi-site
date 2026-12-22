"""Tier 3 Cross-Feature Pairwise Interactions — Cross-Repo Protocol, SiteReady Wiring & Viral Multi-Engine Loops.

Verifies cross-repository parity (siteready-cloud-private <-> agi-site <-> siteready-ai <-> MCP repos)
and runs GA4 coverage checks without mutating any live repository file.
"""
from __future__ import annotations

import csv
import io
import json
import re
import shutil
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
    AGISCORECARD_MCP,
    EXPECTED_INDEXNOW_KEYS,
    SHOPIFY_WOO_DPP,
    SITEREADY_AI,
    SITEREADY_CLOUD,
    VERIFIED_AI_FREE_TIERS,
    discover_csv_files_recursive,
    parse_json_stdout,
    read_json_required,
    read_text_required,
    require_file,
    run_cmd,
    run_python_script,
    run_stdio_mcp_rpc,
    strip_js_ts_comments,
)


class TestTier3CrossRepoAndViralWiring(unittest.TestCase):
    """Cross-feature & cross-repo pairwise integration tests."""

    # ------------------------------------------------------------------
    # 1. SiteReady /vs/profound <-> sitemap <-> llms.txt <-> crawler-policy <-> registry.json <-> coverage.py
    # ------------------------------------------------------------------
    def test_pair_siteready_vs_profound_sitemap_llms_crawler_and_analytics_coverage(self) -> None:
        web_src = SITEREADY_CLOUD / "apps" / "web" / "src"
        require_file(web_src / "app" / "(marketing)" / "vs" / "profound" / "page.tsx", self, feature="F08")

        sitemap = read_text_required(web_src / "app" / "sitemap.ts", self, feature="F08")
        self.assertIn("/vs/profound", sitemap, "[F08/T3] apps/web/src/app/sitemap.ts must include /vs/profound")

        llms = read_text_required(web_src / "lib" / "site-llms-txt.ts", self, feature="F08")
        self.assertIn("/vs/profound", llms, "[F08/T3] apps/web/src/lib/site-llms-txt.ts must advertise /vs/profound")

        # Crawler policy must not block Dual A2A cards and must preserve /01 & /p noindex
        crawler = read_text_required(web_src / "lib" / "seo" / "crawler-policy.ts", self, feature="F09")
        self.assertNotIn('"/.well-known/"', crawler, "[F09/T3] crawler-policy.ts must not disallow /.well-known/")
        self.assertTrue(
            "agent-card.json" in crawler or "agent.json" in crawler or "/api/public/audit-json" in crawler,
            "[F09/T3] crawler-policy.ts should explicitly allow Dual A2A / public audit-json surfaces for AI crawlers",
        )

        # Dual A2A card in siteready-cloud-private references live /api/mcp & /api/public/audit-json
        wk = web_src / "app" / ".well-known"
        a2a_text = (
            read_text_required(wk / "agent-card.json" / "route.ts", self, feature="F09")
            + "\n"
            + read_text_required(wk / "agent.json" / "route.ts", self, feature="F09")
        )
        # Include any shared lib file imported from @/lib/
        for mod_rel in re.findall(r"""from\s+["']@/lib/([^"']+)["']""", a2a_text):
            for ext in (".ts", ".tsx", "/index.ts"):
                cand = web_src / "lib" / f"{mod_rel}{ext}"
                if cand.is_file():
                    a2a_text += "\n" + cand.read_text(encoding="utf-8")
        self.assertIn("/api/mcp", a2a_text, "[F09/T3] SiteReady A2A card must reference /api/mcp")
        self.assertIn("/api/public/audit-json", a2a_text, "[F09/T3] SiteReady A2A card must reference /api/public/audit-json")

        # Cross-repo registry.json + read-only coverage.py --site siteready MUST pass!
        run_python_script(
            AGI_SITE / "tools" / "fleet-analytics" / "coverage.py",
            ["--site", "siteready"],
            tc=self,
            feature="F12/F08",
        )

    # ------------------------------------------------------------------
    # 2. SiteReady 6-Host Index Sync <-> On-Disk agi-site IndexNow Keys
    # ------------------------------------------------------------------
    def test_pair_6_host_index_sync_matches_on_disk_agi_site_indexnow_keys(self) -> None:
        # Read actual key files on disk in agi-site
        disk_keys = {
            "agiscorecard.com": read_text_required(
                AGI_SITE / "sites" / "agiscorecard" / "16507d8e1997c4be371f5fbaf7ac1985.txt",
                self,
                feature="F09",
            ).strip(),
            "getecoback.com": read_text_required(
                AGI_SITE / "sites" / "getecoback" / "site" / "dc2860e32f47689a11c7bc07a21f6ffb.txt",
                self,
                feature="F09",
            ).strip(),
            "thedollscout.com": read_text_required(
                AGI_SITE / "sites" / "thedollscout" / "0252657e77641154c50b39045dc829f8.txt",
                self,
                feature="F09",
            ).strip(),
            "source.agiscorecard.com": read_text_required(
                AGI_SITE / "sites" / "buysomething" / "site" / "16507d8e1997c4be371f5fbaf7ac1985.txt",
                self,
                feature="F09",
            ).strip(),
            "baipiaoji.com": read_text_required(
                AGI_SITE / "sites" / "baipiaoji" / "data" / "indexnow-key.txt",
                self,
                feature="F09",
            ).strip(),
        }
        proc = run_cmd(
            ["node", "tools/seo/post-deploy-fleet-index-sync.mjs", "--dry-run"],
            cwd=SITEREADY_CLOUD,
            timeout=20,
        )
        self.assertEqual(proc.returncode, 0, f"[F09/T3] index-sync failed:\n{proc.stderr}")
        doc = parse_json_stdout(proc, self, feature="F09", context="6-host index sync")
        by_host = {d["host"]: d["indexNowKey"] for d in (doc.get("domains") or []) if isinstance(d, dict)}
        self.assertEqual(set(by_host.keys()), set(ACTIVE_6_HOSTS))
        for host, key in disk_keys.items():
            self.assertEqual(by_host.get(host), key, f"[F09/T3] IndexNow key drift for {host}: {by_host.get(host)} != {key}")
        self.assertEqual(by_host.get("siteready.agiscorecard.com"), EXPECTED_INDEXNOW_KEYS["siteready.agiscorecard.com"])

    # ------------------------------------------------------------------
    # 3. agiscorecard-mcp Version Parity <-> Live Worker MCP_SERVER_INFO
    # ------------------------------------------------------------------
    def test_pair_agiscorecard_mcp_version_matches_live_analytics_worker(self) -> None:
        worker_src = read_text_required(
            AGI_SITE / "sites" / "agiscorecard" / "tools" / "analytics-worker" / "index.js",
            self,
            feature="F11",
        )
        m = re.search(r"MCP_SERVER_INFO\s*=\s*\{[^}]*version\s*:\s*['\"]([^'\"]+)['\"]", worker_src)
        self.assertIsNotNone(m, "[F11/T3] Could not parse MCP_SERVER_INFO.version from agiscorecard analytics-worker/index.js")
        assert m is not None
        live_ver = m.group(1)

        srv = read_json_required(AGISCORECARD_MCP / "server.json", self, feature="F11")
        pkg = read_json_required(AGISCORECARD_MCP / "package.json", self, feature="F11")
        self.assertEqual(srv.get("version"), live_ver, f"[F11/T3] server.json {srv.get('version')} != live worker {live_ver}")
        self.assertEqual(pkg.get("version"), live_ver, f"[F11/T3] package.json {pkg.get('version')} != live worker {live_ver}")

        res = run_stdio_mcp_rpc(
            ["node", "mcp-stdio.mjs"],
            [
                {
                    "jsonrpc": "2.0",
                    "id": 1,
                    "method": "initialize",
                    "params": {
                        "protocolVersion": "2025-06-18",
                        "capabilities": {},
                        "clientInfo": {"name": "e2e-parity", "version": "1.0.0"},
                    },
                }
            ],
            cwd=AGISCORECARD_MCP,
            tc=self,
            feature="F11",
        )
        stdio_ver = (((res.get(1) or {}).get("result") or {}).get("serverInfo") or {}).get("version")
        self.assertEqual(stdio_ver, live_ver, f"[F11/T3] stdio serverInfo.version {stdio_ver} != live worker {live_ver}")

    # ------------------------------------------------------------------
    # 4. siteready-ai <-> shopify-woocommerce-eu-battery-dpp Bidirectional Links
    # ------------------------------------------------------------------
    def test_pair_siteready_ai_bidirectional_cross_link_with_shopify_woo_dpp(self) -> None:
        sr_readme = read_text_required(SITEREADY_AI / "README.md", self, feature="F10")
        sw_readme = read_text_required(SHOPIFY_WOO_DPP / "README.md", self, feature="F10")
        self.assertIn("shopify-woocommerce-eu-battery-dpp", sr_readme)
        self.assertIn("github.com/f-tiger/siteready-ai", sw_readme)
        self.assertIn("siteready.agiscorecard.com/eu-battery", sw_readme)

        # Verify Shopify/WooCommerce drop-in templates preserve zero-cookie / zero external JS
        liquid = read_text_required(
            SHOPIFY_WOO_DPP / "shopify" / "sections" / "eu-battery-dpp-block.liquid",
            self,
            feature="F10",
        )
        php = strip_js_ts_comments(
            read_text_required(
                SHOPIFY_WOO_DPP / "woocommerce" / "siteready-eu-compliance" / "siteready-eu-compliance.php",
                self,
                feature="F10",
            )
        )
        for tok in ("googletagmanager", "gtag(", "document.cookie"):
            self.assertNotIn(tok, liquid, f"[F10/T3] Shopify DPP liquid leaked '{tok}'")
            self.assertNotIn(tok, php, f"[F10/T3] WooCommerce DPP plugin leaked '{tok}'")

    # ------------------------------------------------------------------
    # 5. verified-ai-free-tiers limits.json <-> CSV Parity & BaiPiaoJi Cross-Links
    # ------------------------------------------------------------------
    def test_pair_verified_ai_free_tiers_json_csv_parity_and_bpj_links(self) -> None:
        limits = read_json_required(VERIFIED_AI_FREE_TIERS / "limits.json", self, feature="F11")
        tools = limits.get("tools") or []
        self.assertEqual(int(limits.get("count") or 0), len(tools), "[F11/T3] limits.json count != len(tools)")

        csv_files = discover_csv_files_recursive(VERIFIED_AI_FREE_TIERS)
        self.assertTrue(csv_files, "[F11/T3] Missing CSV dataset anywhere under verified-ai-free-tiers")
        rows = list(csv.DictReader(io.StringIO(csv_files[0].read_text(encoding="utf-8"))))
        self.assertEqual(
            len(rows),
            len(tools),
            f"[F11/T3] CSV row count ({len(rows)}) in {csv_files[0].name} != limits.json tools count ({len(tools)})",
        )

        # Offline stdio tool lookup works cleanly
        res = run_stdio_mcp_rpc(
            ["node", "mcp-stdio.mjs"],
            [
                {
                    "jsonrpc": "2.0",
                    "id": 1,
                    "method": "initialize",
                    "params": {
                        "protocolVersion": "2025-06-18",
                        "capabilities": {},
                        "clientInfo": {"name": "e2e-parity", "version": "1.0.0"},
                    },
                },
                {
                    "jsonrpc": "2.0",
                    "id": 2,
                    "method": "tools/call",
                    "params": {"name": "get_free_tier_limit", "arguments": {"slug": "deepseek"}},
                },
            ],
            cwd=VERIFIED_AI_FREE_TIERS,
            tc=self,
            feature="F11",
        )
        r2 = (res.get(2) or {}).get("result") or {}
        self.assertFalse(r2.get("isError"), f"[F11/T3] verified-ai-free-tiers get_free_tier_limit failed: {r2}")

    # ------------------------------------------------------------------
    # 6. Multi-Engine Viral b_c > 0 Artifacts + Backlinks + Growth Pack + MCP Usage
    # ------------------------------------------------------------------
    def test_pair_multi_engine_viral_artifacts_backlinks_growth_pack_and_mcp_usage(self) -> None:
        # F0 BOFU bridges + badges + backlinks
        run_python_script(
            AGI_SITE / "sites" / "agiscorecard" / "tools" / "build_article_bofu_bridges.py",
            ["--check"],
            tc=self,
            feature="F20",
        )
        run_python_script(AGI_SITE / "tools" / "fleet" / "backlinks.py", ["--selftest"], tc=self, feature="F20")
        run_python_script(AGI_SITE / "tools" / "fleet" / "mcp_usage.py", ["--selftest"], tc=self, feature="F13")

        # E4 index.html references /embed/tradetwin-widget.js which actually exists on disk
        require_file(AGI_SITE / "sites" / "buysomething" / "site" / "embed" / "tradetwin-widget.js", self, feature="F19")
        e4_index = read_text_required(AGI_SITE / "sites" / "buysomething" / "site" / "index.html", self, feature="F19")
        self.assertIn("/embed/tradetwin-widget.js", e4_index)
        self.assertIn("/api/creem/checkout?sku=pack", e4_index)
        self.assertIn("/api/creem/checkout?sku=tradetwin", e4_index)

        # E5 verify-badge endpoint + featured-badge.svg both exist on disk
        require_file(AGI_SITE / "sites" / "baipiaoji" / "functions" / "api" / "verify-badge.js", self, feature="F17")
        require_file(AGI_SITE / "sites" / "baipiaoji" / "assets" / "featured-badge.svg", self, feature="F17")

        # E1 all 7 widget files exist on disk
        for w in (
            "btu.html",
            "fenster-kondenswasser.html",
            "keller-entfeuchter.html",
            "stromkosten.html",
            "taupunkt.html",
            "ventil-adapter.html",
            "waesche-kosten.html",
        ):
            require_file(AGI_SITE / "sites" / "getecoback" / "site" / "widgets" / w, self, feature="F18")

    # ------------------------------------------------------------------
    # 7. New HTML Leaderboards GA4 Coverage (Zero-Mutation Temp Copy for buysomething)
    # ------------------------------------------------------------------
    def test_pair_html_leaderboards_pass_ga4_coverage_with_zero_repo_mutation(self) -> None:
        cov_script = AGI_SITE / "tools" / "fleet-analytics" / "coverage.py"
        # Direct read-only coverage on agi and eco (includes new E1 leaderboard/tco-entfeuchter-2026.html!)
        require_file(
            AGI_SITE / "sites" / "getecoback" / "site" / "leaderboard" / "tco-entfeuchter-2026.html",
            self,
            feature="F14-E1",
        )
        run_python_script(cov_script, ["--site", "agi"], tc=self, feature="F20/GA4")
        run_python_script(cov_script, ["--site", "eco"], tc=self, feature="F14/GA4")

        # Isolated temp-copy coverage test for buysomething (including new tariff-shock-index.html)
        bs_src = AGI_SITE / "sites" / "buysomething" / "site"
        require_file(bs_src / "tariff-shock-index.html", self, feature="F14-E4")
        with tempfile.TemporaryDirectory() as tmp:
            tmp_bs = Path(tmp) / "buysomething-site"
            shutil.copytree(bs_src, tmp_bs)
            # Run --write then read-only verify STRICTLY inside tmp_bs (zero repo mutation!)
            run_python_script(
                cov_script,
                ["--site", "buysomething", "--out", str(tmp_bs), "--write"],
                tc=self,
                feature="F14/GA4",
            )
            run_python_script(
                cov_script,
                ["--site", "buysomething", "--out", str(tmp_bs)],
                tc=self,
                feature="F14/GA4",
            )


if __name__ == "__main__":
    unittest.main()
