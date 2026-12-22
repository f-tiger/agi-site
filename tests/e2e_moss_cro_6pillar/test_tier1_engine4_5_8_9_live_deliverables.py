"""Tier 1 Feature Coverage — Engines 4, 5, 8 & 9 Live Deliverables (F08, F14, F17, F18, F19, F20).

Covers:
- F08: SiteReady /vs/profound vacuum rescue, n=273 Ego-Bait Leaderboard & 1-click badge drawer
- F14: 4 agi-site Ego-Bait Leaderboards, DR96 datasets & n8n templates
- F17: E5 BaiPiaoJi b_c > 0 SVG badge flywheel + live Resend opt-in subs + OAuth receipt + ad-draft rescue
- F18: E1 7-widget iframe embed modal & E3 shareable collector card + above-fold US /dp/ CTAs
- F19: E4 above-fold $29/$39 Creem Card CTA & 1-click TradeTwin widget embed
- F20: F0 remaining 5 high-dwell BOFU bridges (incl. cn.html), badges & revived backlinks.py
"""
from __future__ import annotations

import re
import sys
import unittest
from pathlib import Path

_THIS_DIR = str(Path(__file__).resolve().parent)
if _THIS_DIR not in sys.path:
    sys.path.insert(0, _THIS_DIR)

from _helpers import (
    AGI_SITE,
    SITEREADY_CLOUD,
    read_bpj_scripts_corpus,
    read_bpj_source_or_dist,
    read_json_required,
    read_text_required,
    require_dir,
    require_file,
    resolve_nextjs_page_corpus,
    run_python_script,
    strip_js_ts_comments,
    validate_n8n_template,
)


def _find_n8n_file(search_roots: tuple[Path, ...], stem_fragment: str) -> Path | None:
    for root in search_roots:
        if not root.is_dir():
            continue
        for cand in sorted(root.rglob("*.json")):
            if stem_fragment in cand.name.lower():
                return cand
    return None


class TestTier1Engine4589LiveDeliverables(unittest.TestCase):
    """Isolated happy-path coverage for Engines 4, 5, 8 & 9 deliverables across all 6 active hosts."""

    # ------------------------------------------------------------------
    # F08 — SiteReady /vs/profound & n=273 Leaderboard + Badge Drawer
    # ------------------------------------------------------------------
    def test_f08_siteready_vs_profound_vacuum_page_factual_and_cited(self) -> None:
        page = (
            SITEREADY_CLOUD
            / "apps"
            / "web"
            / "src"
            / "app"
            / "(marketing)"
            / "vs"
            / "profound"
            / "page.tsx"
        )
        src = read_text_required(page, self, feature="F08", desc="SiteReady /vs/profound vacuum rescue page")
        self.assertRegex(
            src,
            re.compile(r"profound", re.I),
            "[F08] /vs/profound/page.tsx must reference Profound",
        )
        self.assertRegex(
            src,
            re.compile(r"(sept|september)\s*2026|2026-09|tryprofound\.com/pricing|retired.*starter", re.I),
            "[F08] /vs/profound/page.tsx must factually cite Profound's Sept 2026 Starter/Growth self-serve retirement",
        )
        for price in ("$9.90", "$29", "$79", "$99", "$499"):
            self.assertIn(price, src, f"[F08] /vs/profound/page.tsx must display SiteReady self-serve tier '{price}'")
        self.assertTrue(
            "AuditScannerWidget" in src or "/check/" in src or 'href="/"' in src or "href=\"/pricing\"" in src,
            "[F08] /vs/profound/page.tsx must include a 30s instant free scan CTA",
        )
        self.assertIn("/vs/profound", src, "[F08] /vs/profound/page.tsx must declare canonical /vs/profound")

    def test_f08_siteready_benchmarks_n273_and_scorecard_badge_drawer(self) -> None:
        web_src = SITEREADY_CLOUD / "apps" / "web" / "src"
        mkt = web_src / "app" / "(marketing)"
        bench_path = mkt / "benchmarks" / "page.tsx"
        check_path = mkt / "check" / "[domain]" / "page.tsx"
        woo_path = mkt / "woocommerce-ai-shopping-rescue" / "page.tsx"

        bench_raw = read_text_required(bench_path, self, feature="F08", desc="SiteReady /benchmarks")
        self.assertIn("273", bench_raw, "[F08] /benchmarks must preserve n=273 real EU SMB + OSS cohort")
        self.assertIn("CC-BY-4.0", bench_raw, "[F08] /benchmarks must declare CC-BY-4.0 Dataset license")

        require_file(check_path, self, feature="F08", desc="SiteReady /check/[domain]")
        require_file(woo_path, self, feature="F08", desc="SiteReady /woocommerce-ai-shopping-rescue")

        bench_corpus = resolve_nextjs_page_corpus(bench_path, web_src)
        check_corpus = resolve_nextjs_page_corpus(check_path, web_src)
        woo_corpus = resolve_nextjs_page_corpus(woo_path, web_src)

        self.assertIn(
            "/api/scorecard/badge/",
            bench_corpus,
            "[F08] /benchmarks (including imported components) must surface 1-click copyable /api/scorecard/badge/[domain] SVG badge drawer",
        )
        self.assertIn(
            "/api/scorecard/badge/",
            check_corpus,
            "[F08] /check/[domain] (including imported components) must surface copyable /api/scorecard/badge/[domain] SVG badge",
        )
        self.assertIn(
            "/api/scorecard/badge/",
            woo_corpus,
            "[F08] /woocommerce-ai-shopping-rescue (including imported components) must surface /api/scorecard/badge/[domain] SVG badge drawer",
        )

    # ------------------------------------------------------------------
    # F14 — 4 Live Public Ego-Bait Leaderboards, DR96 Datasets & n8n Templates
    # ------------------------------------------------------------------
    def test_f14_four_agi_site_ego_bait_leaderboards_exist_with_real_data(self) -> None:
        static_boards = (
            ("E4", AGI_SITE / "sites" / "buysomething" / "site" / "tariff-shock-index.html", "source.agiscorecard.com"),
            ("E3", AGI_SITE / "sites" / "thedollscout" / "leaderboard" / "pull-odds.html", "thedollscout.com"),
            ("E1", AGI_SITE / "sites" / "getecoback" / "site" / "leaderboard" / "tco-entfeuchter-2026.html", "getecoback.com"),
        )
        for eng, path, host in static_boards:
            html = read_text_required(path, self, feature=f"F14-{eng}", desc=f"{eng} Ego-Bait leaderboard")
            self.assertIn('rel="canonical"', html, f"[F14-{eng}] {path.name} missing canonical link")
            self.assertIn(host, html, f"[F14-{eng}] {path.name} missing canonical host {host}")
            self.assertRegex(
                html,
                re.compile(r"<tr\b|<table\b|Dataset|ItemList", re.I),
                f"[F14-{eng}] {path.name} must render real ranked data table/rows",
            )
            self.assertNotRegex(
                html,
                re.compile(r"\b(?:TODO|TBD|LOREM IPSUM|PLACEHOLDER)\b", re.I),
                f"[F14-{eng}] {path.name} contains placeholder text",
            )

        # E5 baipiaoji shrinkflation leaderboard (source/dist HTML OR emitted by build.mjs)
        bpj_p, bpj_html = read_bpj_source_or_dist("leaderboard/shrinkflation.html")
        if bpj_html is not None:
            self.assertIn("baipiaoji.com", bpj_html, f"[F14-E5] {bpj_p} missing baipiaoji.com canonical")
            self.assertRegex(bpj_html, re.compile(r"<table\b|<tr\b|Dataset|ItemList", re.I))
        else:
            corpus = read_bpj_scripts_corpus(strip_comments=True)
            self.assertIn(
                "leaderboard/shrinkflation.html",
                corpus,
                "[F14-E5] Missing E5 leaderboard/shrinkflation.html in source and scripts/*.mjs",
            )

    def test_f14_dr96_datasets_monday_workflow_and_agi_site_n8n_templates(self) -> None:
        # Both DR96 datasets
        for ds_name in ("us-china-hts-section-301", "blind-box-pull-rates"):
            ds_dir = require_dir(AGI_SITE / "datasets" / ds_name, self, feature="F14", desc=f"DR96 dataset {ds_name}")
            require_file(ds_dir / "datapackage.json", self, feature="F14")
            require_file(ds_dir / "README.md", self, feature="F14")
            lic_candidates = [ds_dir / "LICENSE", ds_dir / "LICENSE.txt", ds_dir / "LICENSE.md"]
            self.assertTrue(
                any(p.is_file() for p in lic_candidates),
                f"[F14] datasets/{ds_name} missing CC-BY-4.0 LICENSE file",
            )
            data_files = list(ds_dir.rglob("*.csv")) + list(ds_dir.rglob("*.json"))
            non_meta = [p for p in data_files if p.name != "datapackage.json"]
            self.assertTrue(non_meta, f"[F14] datasets/{ds_name} missing CSV/JSON data export")

        # E3 export script & E4 Monday workflow wiring
        require_file(
            AGI_SITE / "sites" / "thedollscout" / "scripts" / "export_dr96_dataset.py",
            self,
            feature="F14",
            desc="E3 DR96 dataset exporter",
        )
        run_python_script(
            AGI_SITE / "sites" / "buysomething" / "tools" / "export_dr96_dataset.py",
            ["--selftest"],
            tc=self,
            feature="F14",
        )
        deploy_bs = read_text_required(
            AGI_SITE / ".github" / "workflows" / "deploy-buysomething.yml",
            self,
            feature="F14",
        )
        self.assertIn(
            "export_dr96_dataset.py",
            deploy_bs,
            "[F14] deploy-buysomething.yml must invoke export_dr96_dataset.py in Monday workflow",
        )

        # Two agi-site n8n templates
        e4_n8n = _find_n8n_file(
            (AGI_SITE / "sites" / "buysomething", AGI_SITE / "datasets" / "us-china-hts-section-301"),
            "n8n-tariff-recall-alert",
        )
        self.assertIsNotNone(
            e4_n8n,
            "[F14] Missing E4 n8n template matching '*n8n-tariff-recall-alert*.json' under sites/buysomething or datasets/",
        )
        assert e4_n8n is not None
        validate_n8n_template(
            e4_n8n,
            self,
            feature="F14-E4",
            expected_host_tokens=("source.agiscorecard.com", "raw.githubusercontent.com/f-tiger/agi-site"),
        )

        e3_n8n = _find_n8n_file(
            (AGI_SITE / "sites" / "thedollscout", AGI_SITE / "datasets" / "blind-box-pull-rates"),
            "n8n-pull-odds-tracker",
        )
        self.assertIsNotNone(
            e3_n8n,
            "[F14] Missing E3 n8n template matching '*n8n-pull-odds-tracker*.json' under sites/thedollscout or datasets/",
        )
        assert e3_n8n is not None
        validate_n8n_template(
            e3_n8n,
            self,
            feature="F14-E3",
            expected_host_tokens=("thedollscout.com", "raw.githubusercontent.com/f-tiger/agi-site"),
        )

    # ------------------------------------------------------------------
    # F17 — E5 BaiPiaoJi b_c > 0 Badge Flywheel + Opt-in Resend + OAuth Receipt + Ad-Draft Rescue
    # ------------------------------------------------------------------
    def test_f17_baipiaoji_optin_resend_subs_oauth_receipt_and_ad_draft_rescue(self) -> None:
        api = AGI_SITE / "sites" / "baipiaoji" / "functions" / "api"
        dispatch = strip_js_ts_comments(read_text_required(api / "dispatch-changes.js", self, feature="F17"))
        self.assertIn("RESEND_API_KEY", dispatch, "[F17] dispatch-changes.js must wire live RESEND_API_KEY")
        self.assertRegex(
            dispatch,
            re.compile(r"FROM\s+subs\b", re.I),
            "[F17] dispatch-changes.js must target opt-in D1 'subs' table",
        )
        self.assertIn("List-Unsubscribe", dispatch, "[F17] dispatch-changes.js must include RFC 8058 List-Unsubscribe header")
        self.assertIn(
            "List-Unsubscribe-Post",
            dispatch,
            "[F17] dispatch-changes.js must include RFC 8058 List-Unsubscribe-Post one-click header",
        )

        submit_js = strip_js_ts_comments(read_text_required(api / "submit.js", self, feature="F17"))
        self.assertIn(
            "RESEND_API_KEY",
            submit_js,
            "[F17] submit.js must send 0-sec transactional receipt via RESEND_API_KEY for authenticated OAuth users",
        )

        ad_draft = strip_js_ts_comments(read_text_required(api / "ad-draft.js", self, feature="F17"))
        self.assertRegex(
            ad_draft,
            re.compile(r"rescue|abandoned|remind|RESEND_API_KEY|sendRescue", re.I),
            "[F17] ad-draft.js must implement abandoned Creem ad-draft rescue (not merely return checkout_url)",
        )

    def test_f17_baipiaoji_submit_ux_preselected_svg_badge_and_live_verify_button(self) -> None:
        corpus = read_bpj_scripts_corpus(strip_comments=True)
        self.assertIn("featured-badge.svg", corpus, "[F17] /submit UI must include copyable SVG badge")
        self.assertIn(
            "/api/verify-badge",
            corpus,
            "[F17] /submit post-submit UI must wire live /api/verify-badge verification button",
        )
        # Must perform a real live POST fetch to /api/verify-badge (not just static CSS/prose!)
        self.assertRegex(
            corpus,
            re.compile(
                r"(?:apiPath\s*=\s*['\"]/api/verify-badge['\"][\s\S]{0,200}fetch\s*\(\s*apiPath|fetch\s*\(\s*['\"`][^'\"`]*/api/verify-badge)",
                re.I,
            ),
            "[F17] /submit post-submit UI in scripts/build.mjs must execute a real live fetch() call to /api/verify-badge",
        )
        self.assertRegex(
            corpus,
            re.compile(r"method\s*:\s*['\"]POST['\"]", re.I),
            "[F17] /submit /api/verify-badge fetch must use POST",
        )
        # Must provide pre-selected badge snippet tab + copy control
        self.assertRegex(
            corpus,
            re.compile(r"BADGE_SNIPPETS|aria-selected|\.select\s*\(\s*\)", re.I),
            "[F17] /submit post-submit UI must render pre-selected badge snippet tab/selection control",
        )
        self.assertRegex(
            corpus,
            re.compile(r"navigator\.clipboard|execCommand\s*\(\s*['\"]copy['\"]", re.I),
            "[F17] /submit post-submit UI must wire 1-click copy control for the pre-selected SVG badge snippet",
        )

    # ------------------------------------------------------------------
    # F18 — E1 7-Widget Embed Modal & E3 Shareable Collector Card + US /dp/
    # ------------------------------------------------------------------
    def test_f18_ecoback_7_widget_iframe_embed_modal_and_tco_share_url(self) -> None:
        bs_src = read_text_required(
            AGI_SITE / "sites" / "getecoback" / "tools" / "build_structure.py",
            self,
            feature="F18-E1",
        )
        expected_widgets = (
            "btu",
            "fenster-kondenswasser",
            "keller-entfeuchter",
            "stromkosten",
            "taupunkt",
            "ventil-adapter",
            "waesche-kosten",
        )
        for w in expected_widgets:
            self.assertIn(
                f"widgets/{w}.html",
                bs_src,
                f"[F18-E1] build_structure.py must map all 7 widgets; missing 'widgets/{w}.html'",
            )
        self.assertRegex(
            bs_src,
            re.compile(r"iframe|einbetten|embed", re.I),
            "[F18-E1] build_structure.py must inject 1-click iframe embed modal for widgets",
        )
        self.assertRegex(
            bs_src,
            re.compile(r"tco|share|teilen|URLSearchParams|clipboard", re.I),
            "[F18-E1] build_structure.py must support copyable/shareable embed & TCO verdict URL",
        )

    def test_f18_thedollscout_shareable_collector_card_and_above_fold_us_dp_ctas(self) -> None:
        tds = AGI_SITE / "sites" / "thedollscout"
        wish = read_text_required(tds / "collecting" / "wish-card.html", self, feature="F18-E3")
        tracker = read_text_required(tds / "collection-tracker.html", self, feature="F18-E3")
        combined_cards = wish + "\n" + tracker
        # Require net-new F18 watermarked PNG export + shareable URL params (NOT just pre-existing clipboard!)
        self.assertRegex(
            combined_cards,
            re.compile(r"toDataURL\s*\(\s*['\"]image/png['\"]|watermark|toBlob\s*\(", re.I),
            "[F18-E3] wish-card.html / collection-tracker.html must ship net-new watermarked PNG export (toDataURL/watermark/toBlob)",
        )
        self.assertRegex(
            combined_cards,
            re.compile(r"URLSearchParams|shareUrl|shareLink|pull-odds|\?(?:wish|iso|card)=", re.I),
            "[F18-E3] wish-card.html / collection-tracker.html must ship net-new shareable URL params / pull-odds card link (b_c > 0)",
        )

        # Prominent above-fold quick-shop US /dp/ (tag=ecoback0d-20) CTA strip on BOTH brands/smiski and series/
        for rel in ("brands/smiski.html", "series/smiski-series1.html"):
            page_html = read_text_required(tds / rel, self, feature="F18-E3")
            body_start = page_html.lower().find("<body")
            above_fold = page_html[max(0, body_start) : max(0, body_start) + 9000]
            self.assertRegex(
                above_fold,
                re.compile(r"amazon\.com/dp/[A-Z0-9]{10}[^\"]*tag=ecoback0d-20", re.I),
                f"[F18-E3] sites/thedollscout/{rel} must place a direct US amazon.com/dp/ (tag=ecoback0d-20) CTA above the fold",
            )
            self.assertRegex(
                above_fold,
                re.compile(r"quick[-_]?shop|shop[-_]?cta|buy[-_]?strip|amazon\.com/dp/", re.I),
                f"[F18-E3] sites/thedollscout/{rel} must render an above-fold quick-shop US /dp/ strip",
            )

    # ------------------------------------------------------------------
    # F19 — E4 BuySomething Above-Fold $29/$39 Creem CTA & 1-Click Embed
    # ------------------------------------------------------------------
    def test_f19_buysomething_above_fold_29_39_creem_cta_and_tradetwin_embed(self) -> None:
        index_html = read_text_required(
            AGI_SITE / "sites" / "buysomething" / "site" / "index.html",
            self,
            feature="F19",
        )
        # Extract hero section (first <section ...> ... </section>)
        m_hero = re.search(r"<section\b[^>]*class=\"[^\"]*hero[^\"]*\"[\s\S]*?</section>", index_html, re.I)
        hero_slice = m_hero.group(0) if m_hero else index_html[:6500]
        self.assertIn(
            "/api/creem/checkout?sku=pack",
            hero_slice,
            "[F19] sites/buysomething/site/index.html hero must surface 0-hop $29 /api/creem/checkout?sku=pack CTA above the fold",
        )
        self.assertIn(
            "/api/creem/checkout?sku=tradetwin",
            hero_slice,
            "[F19] sites/buysomething/site/index.html hero must surface 0-hop $39 /api/creem/checkout?sku=tradetwin CTA above the fold",
        )
        self.assertIn(
            "data-sr-checkout-sku",
            hero_slice,
            "[F19] Hero Creem CTA must preserve data-sr-checkout-sku so sourceradar_checkout_click fires automatically",
        )
        self.assertIn(
            "/embed/tradetwin-widget.js",
            index_html,
            "[F19] sites/buysomething/site/index.html must include 1-click embed drawer for /embed/tradetwin-widget.js",
        )

    # ------------------------------------------------------------------
    # F20 — F0 AGIScorecard 5 Remaining BOFU Bridges, Badges & Backlinks
    # ------------------------------------------------------------------
    def test_f20_agiscorecard_all_5_remaining_high_dwell_bofu_bridges_and_badges(self) -> None:
        agi = AGI_SITE / "sites" / "agiscorecard"
        remaining_5 = (
            "situational-awareness-summary.html",
            "how-close-is-agi.html",
            "who-is-leopold-aschenbrenner.html",
            "ja/who-is-leopold-aschenbrenner.html",
            "cn.html",
        )
        for rel in remaining_5:
            html = read_text_required(agi / rel, self, feature="F20", desc=f"F0 high-dwell page {rel}")
            self.assertIn(
                'data-agi-bofu-bridge="1"',
                html,
                f"[F20] sites/agiscorecard/{rel} missing injected BOFU bridge (data-agi-bofu-bridge=\"1\")",
            )
        run_python_script(
            agi / "tools" / "build_article_bofu_bridges.py",
            ["--check"],
            tc=self,
            feature="F20",
        )
        # Badges and widget exist and are promoted
        require_file(agi / "widget.html", self, feature="F20")
        for svg in ("agi-2027.svg", "scorecard.svg", "thesis-tracker.svg"):
            require_file(agi / "badge" / svg, self, feature="F20")

    def test_f20_backlinks_tracker_revived_and_selftest_passes(self) -> None:
        run_python_script(AGI_SITE / "tools" / "fleet" / "backlinks.py", ["--selftest"], tc=self, feature="F20")
        doc = read_json_required(AGI_SITE / "data" / "fleet-backlinks.json", self, feature="F20")
        self.assertIsInstance(doc, dict, "[F20] data/fleet-backlinks.json must be valid JSON object")
        generated = str(doc.get("generated") or doc.get("generated_at") or "")
        self.assertGreaterEqual(
            generated,
            "2026-12-22",
            f"[F20] data/fleet-backlinks.json is stale (generated={generated!r} < '2026-12-22'); M4/M5 must revive backlinks.py and refresh the snapshot",
        )
        frozen_names = ("goldrush", "gridlings", "gamesledger", "after35", "learn", "fanzha", "firstjob", "codeword", "powerbill")
        errors_blob = " ".join(str(x) for x in (doc.get("errors") or [])).lower()
        earned_blob = " ".join(str((x or {}).get("site") or "") for x in (doc.get("earned") or []) if isinstance(x, dict)).lower()
        for frozen in frozen_names:
            self.assertNotIn(
                f"{frozen}:",
                errors_blob,
                f"[F20] Refreshed fleet-backlinks.json errors still track frozen subsite '{frozen}'",
            )
            self.assertNotIn(
                frozen,
                earned_blob,
                f"[F20] Refreshed fleet-backlinks.json earned still tracks frozen subsite '{frozen}'",
            )


if __name__ == "__main__":
    unittest.main()
