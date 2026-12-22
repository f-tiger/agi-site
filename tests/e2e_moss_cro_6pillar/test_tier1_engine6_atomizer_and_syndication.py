"""Tier 1 Feature Coverage — Engine 6 Atomizer & Syndication (F03, F15) + Engine 7 Balanced Video Spoke (F16).

Pure stdlib opaque-box tests. All atomizer runs write exclusively into tempfile.TemporaryDirectory().
"""
from __future__ import annotations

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
    AGI_SITE,
    read_bpj_scripts_corpus,
    read_bpj_source_or_dist,
    read_text_required,
    require_file,
    run_cmd,
    run_python_script,
    scan_no_secrets_or_pii,
    validate_feed_xml,
)

ATOMIZER_SCRIPT = AGI_SITE / "tools" / "fleet" / "opc_content_atomizer.py"
COMBAT_DESK_SCRIPT = AGI_SITE / "tools" / "fleet" / "community_combat_desk.py"
TRADETWIN_PACK_SCRIPT = AGI_SITE / "sites" / "buysomething" / "tools" / "gen_tradetwin_growth_pack.py"
TIKTOK_PUBLISHER = AGI_SITE / "ecoback_shorts" / "tiktok_api_publisher.py"
FLEET_DEMO_MEDIA = AGI_SITE / "tools" / "fleet" / "fleet_demo_media.py"

EXPECTED_8_OUTPUT_STEMS: tuple[str, ...] = (
    "01-web-indexnow.json",
    "02-dataset-release.md",
    "03-agent-protocol-llms-a2a.md",
    "04-x-thread-and-card.svg",
    "05-video-short-hook.json",
    "06-atom-rss-digest.xml",
    "07-viral-embed-badge-n8n.json",
    "08-community-combat-brief-readonly.md",
)


def _sample_launch_manifest() -> dict:
    return {
        "launch_id": "test-launch-2026-w52-dpp",
        "campaign_id": "test-launch-2026-w52-dpp",
        "engine_site": "E2_siteready_b2b",
        "ops_engine_id": "ENG_04_OSS_LEADERBOARDS",
        "title": "EU SMB AI-Readiness & Battery DPP 2027 Benchmark (n=273)",
        "summary": "273 real EU SMB & OSS sites audited for WCAG 2.1 AA, llms.txt v2.1, and 2027-02-18 EU Battery DPP compliance.",
        "canonical_url": "https://siteready.agiscorecard.com/benchmarks",
        "target_url": "https://siteready.agiscorecard.com/benchmarks",
        "host": "siteready.agiscorecard.com",
        "dataset_url": "https://github.com/f-tiger/siteready-ai/tree/main/benchmarks",
        "license": "CC-BY-4.0",
        "published_utc": "2026-12-22T12:00:00Z",
        "key_findings": [
            "n=273 real domains audited offline with deterministic checks",
            "EU Battery Regulation (EU) 2023/1542 cutoff is 2027-02-18",
            "Profound retired self-serve Starter/Growth in Sept 2026",
        ],
        "metrics": [
            {"label": "Audited Sites", "value": 273, "unit": "domains"},
            {"label": "Annex XIII Gates", "value": 24, "unit": "checks"},
            {"label": "Self-Serve Floor", "value": 9.9, "unit": "USD"},
        ],
        "go_short_code": "19",
        "go_url": "https://getecoback.com/go.html#19",
        "cta_url": "https://siteready.agiscorecard.com/vs/profound",
    }


class TestTier1Engine6AtomizerAndSyndication(unittest.TestCase):
    """Isolated happy-path coverage for F03 (1-to-N Atomizer), F15 (Syndication/Feeds/Combat Desk), F16 (Video Spoke)."""

    # ------------------------------------------------------------------
    # F03 — 1-to-N Content Atomization Pipeline (8 Native Outputs)
    # ------------------------------------------------------------------
    def test_f03_atomizer_selftest_passes(self) -> None:
        proc = run_python_script(ATOMIZER_SCRIPT, ["--selftest"], tc=self, feature="F03")
        combined = (proc.stdout + "\n" + proc.stderr).lower()
        self.assertTrue(
            "ok" in combined or "pass" in combined,
            f"[F03] opc_content_atomizer.py --selftest exited 0 without confirmation: {combined[:400]}",
        )

    def test_f03_atomizer_compiles_manifest_into_all_8_synchronized_outputs_in_tempdir(self) -> None:
        require_file(ATOMIZER_SCRIPT, self, feature="F03", desc="1-to-N content atomizer CLI")
        with tempfile.TemporaryDirectory() as tmp:
            tmp_dir = Path(tmp)
            manifest_path = tmp_dir / "manifest.json"
            out_dir = tmp_dir / "pack"
            manifest_path.write_text(json.dumps(_sample_launch_manifest(), indent=2), encoding="utf-8")

            run_python_script(
                ATOMIZER_SCRIPT,
                ["--manifest", str(manifest_path), "--out-dir", str(out_dir)],
                tc=self,
                feature="F03",
            )

            # Outputs may live directly under out_dir or under out_dir/<launch_id>/
            pack_root = out_dir
            if not (out_dir / EXPECTED_8_OUTPUT_STEMS[0]).is_file():
                sub = out_dir / "test-launch-2026-w52-dpp"
                if sub.is_dir():
                    pack_root = sub

            for fname in EXPECTED_8_OUTPUT_STEMS:
                fpath = pack_root / fname
                require_file(fpath, self, feature="F03", desc=f"Atomizer output {fname}")
                self.assertGreater(
                    fpath.stat().st_size,
                    40,
                    f"[F03] Atomizer output {fname} is unexpectedly empty (<40 bytes)",
                )

    def test_f03_atomizer_outputs_parse_valid_json_svg_and_xml(self) -> None:
        require_file(ATOMIZER_SCRIPT, self, feature="F03", desc="1-to-N content atomizer CLI")
        with tempfile.TemporaryDirectory() as tmp:
            tmp_dir = Path(tmp)
            manifest_path = tmp_dir / "manifest.json"
            out_dir = tmp_dir / "pack"
            manifest_path.write_text(json.dumps(_sample_launch_manifest(), indent=2), encoding="utf-8")

            run_python_script(
                ATOMIZER_SCRIPT,
                ["--manifest", str(manifest_path), "--out-dir", str(out_dir)],
                tc=self,
                feature="F03",
            )
            pack_root = out_dir if (out_dir / "01-web-indexnow.json").is_file() else out_dir / "test-launch-2026-w52-dpp"

            # 01, 05, 07 must be valid JSON
            web_idx = json.loads(read_text_required(pack_root / "01-web-indexnow.json", self, feature="F03"))
            self.assertIsInstance(web_idx, dict)
            self.assertIn("siteready.agiscorecard.com", json.dumps(web_idx))

            vid_hook = json.loads(read_text_required(pack_root / "05-video-short-hook.json", self, feature="F03"))
            self.assertIsInstance(vid_hook, dict)
            vid_blob = json.dumps(vid_hook)
            self.assertIn(
                "17:00",
                vid_blob,
                "[F03] 05-video-short-hook.json MUST enforce 17:00 UTC prime-time lock",
            )
            self.assertTrue(
                "go.html" in vid_blob or "short_code" in vid_blob or "go_short_code" in vid_blob,
                "[F03] 05-video-short-hook.json MUST include /go.html or short_code bridge metadata",
            )

            viral_n8n = json.loads(read_text_required(pack_root / "07-viral-embed-badge-n8n.json", self, feature="F03"))
            self.assertIsInstance(viral_n8n, dict)
            viral_blob = json.dumps(viral_n8n)
            self.assertTrue(
                "svg" in viral_blob.lower() or "badge" in viral_blob.lower() or "nodes" in viral_blob,
                "[F03] 07-viral-embed-badge-n8n.json must include badge/embed/n8n payload",
            )

            # 04 must be valid SVG XML
            svg_raw = read_text_required(pack_root / "04-x-thread-and-card.svg", self, feature="F03")
            try:
                svg_el = ET.fromstring(svg_raw.strip())
            except ET.ParseError as exc:
                self.fail(f"[F03] 04-x-thread-and-card.svg is not valid XML/SVG: {exc}")
            self.assertEqual(svg_el.tag.split("}")[-1].lower(), "svg", "[F03] 04-x-thread-and-card.svg root must be <svg>")

            # 06 must be valid Atom/RSS XML
            xml_raw = read_text_required(pack_root / "06-atom-rss-digest.xml", self, feature="F03")
            validate_feed_xml(
                xml_raw,
                self,
                expected_host="siteready.agiscorecard.com",
                feature="F03",
                context="06-atom-rss-digest.xml",
            )

    def test_f03_atomizer_readonly_brief_guard_and_zero_pii_across_all_outputs(self) -> None:
        require_file(ATOMIZER_SCRIPT, self, feature="F03", desc="1-to-N content atomizer CLI")
        with tempfile.TemporaryDirectory() as tmp:
            tmp_dir = Path(tmp)
            manifest_path = tmp_dir / "manifest.json"
            out_dir = tmp_dir / "pack"
            manifest_path.write_text(json.dumps(_sample_launch_manifest(), indent=2), encoding="utf-8")

            run_python_script(
                ATOMIZER_SCRIPT,
                ["--manifest", str(manifest_path), "--out-dir", str(out_dir)],
                tc=self,
                feature="F03",
            )
            pack_root = out_dir if (out_dir / "08-community-combat-brief-readonly.md").is_file() else out_dir / "test-launch-2026-w52-dpp"
            brief = read_text_required(pack_root / "08-community-combat-brief-readonly.md", self, feature="F03")
            self.assertRegex(
                brief,
                re.compile(r"auto_post_allowed\s*[:=]\s*false", re.I),
                "[F03] 08-community-combat-brief-readonly.md MUST declare 'auto_post_allowed: false'",
            )
            self.assertNotIn("oauth.reddit.com/api/comment", brief, "[F03] Brief must never contain auto-post APIs")

            for fpath in sorted(pack_root.iterdir()):
                if fpath.is_file():
                    scan_no_secrets_or_pii(
                        fpath.read_text(encoding="utf-8"),
                        self,
                        feature="F03",
                        context=fpath.name,
                    )

    # ------------------------------------------------------------------
    # F15 — Fixed Creem Copy, RSS/Atom Feeds & Zero-429 Combat Desk
    # ------------------------------------------------------------------
    def test_f15_tradetwin_growth_pack_promotes_live_29_39_creem_card_copy(self) -> None:
        src = read_text_required(TRADETWIN_PACK_SCRIPT, self, feature="F15", desc="TradeTwin growth pack generator")
        self.assertRegex(
            src,
            re.compile(r"creem", re.I),
            "[F15] gen_tradetwin_growth_pack.py must reference live Creem card checkout",
        )
        self.assertTrue(
            "$29" in src and "$39" in src,
            "[F15] gen_tradetwin_growth_pack.py must promote live $29 and $39 tiers (not stale USDT-only copy)",
        )
        self.assertNotRegex(
            src,
            re.compile(r"39\s+USDT\s+only|USDT-only", re.I),
            "[F15] gen_tradetwin_growth_pack.py still contains stale USDT-only gating copy",
        )

    def test_f15_valid_root_feed_xml_across_all_5_agi_site_active_engines(self) -> None:
        # E1, E3, E4, F0 static feed.xml files
        static_feeds = (
            ("E1", AGI_SITE / "sites" / "getecoback" / "site" / "feed.xml", "getecoback.com"),
            ("E3", AGI_SITE / "sites" / "thedollscout" / "feed.xml", "thedollscout.com"),
            ("E4", AGI_SITE / "sites" / "buysomething" / "site" / "feed.xml", "source.agiscorecard.com"),
            ("F0", AGI_SITE / "sites" / "agiscorecard" / "feed.xml", "agiscorecard.com"),
        )
        for engine, fpath, host in static_feeds:
            raw = read_text_required(fpath, self, feature="F15", desc=f"{engine} root feed.xml")
            validate_feed_xml(raw, self, expected_host=host, feature="F15", context=f"{engine}:{fpath.name}")

        # E5 baipiaoji: either source/dist root feed.xml OR build.mjs emits root dist/feed.xml (not just agents/feed.xml)
        bpj_path, bpj_raw = read_bpj_source_or_dist("feed.xml")
        if bpj_raw is not None:
            validate_feed_xml(bpj_raw, self, expected_host="baipiaoji.com", feature="F15", context=str(bpj_path))
        else:
            scripts_corpus = read_bpj_scripts_corpus(strip_comments=True)
            # Check specifically for root dist/feed.xml emission (distinct from agents/feed.xml)
            root_emit = bool(
                re.search(
                    r"""(?:(?:join|resolve)\s*\([^)]*,\s*['"`]feed\.xml['"`]\)|writeFileSync\s*\([^)]*dist/feed\.xml|out\s*\(\s*['"`]feed\.xml['"`]|write\s*\(\s*['"`]feed\.xml['"`])""",
                    scripts_corpus,
                )
            )
            self.assertTrue(
                root_emit,
                "[F15] E5 baipiaoji missing root sites/baipiaoji/feed.xml (and scripts/*.mjs does not emit root dist/feed.xml)",
            )

    def test_f15_community_combat_desk_fixed_siteready_path_e5_rules_and_zero_429_feeds(self) -> None:
        src = read_text_required(COMBAT_DESK_SCRIPT, self, feature="F15", desc="Community Combat Desk")
        self.assertIn(
            "siteready-cloud-private",
            src,
            "[F15] community_combat_desk.py SIBLING_SITEREADY must point to siteready-cloud-private (not stale siteready-ai)",
        )
        self.assertRegex(
            src,
            re.compile(r"baipiaoji", re.I),
            "[F15] community_combat_desk.py must add E5 baipiaoji intent rules/queries",
        )
        # Must add zero-429 public APIs (GitHub, StackExchange, EUR-Lex/ProductHunt)
        zero_429_hits = sum(
            1
            for tok in ("api.github.com", "api.stackexchange.com", "eur-lex.europa.eu", "producthunt")
            if tok in src.lower()
        )
        self.assertGreaterEqual(
            zero_429_hits,
            2,
            "[F15] community_combat_desk.py must add >=2 zero-429 public read-only sources (GitHub/StackExchange/EUR-Lex/ProductHunt)",
        )
        run_python_script(COMBAT_DESK_SCRIPT, ["--selftest"], tc=self, feature="F15")

    # ------------------------------------------------------------------
    # F16 — Engine 7: Balanced AI Video Spoke (Strictly 1 of 10)
    # ------------------------------------------------------------------
    def test_f16_tiktok_publisher_kv_refresh_token_and_19_cta_and_unit_tests(self) -> None:
        src = read_text_required(TIKTOK_PUBLISHER, self, feature="F16", desc="TikTok API publisher")
        self.assertRegex(
            src,
            re.compile(r"cloudflare|workers/accounts|kv/namespaces|CLOUDFLARE_.*KV", re.I),
            "[F16] tiktok_api_publisher.py must implement Cloudflare KV rotated refresh_token persistence",
        )
        self.assertIn(
            "/19",
            src,
            "[F16] tiktok_api_publisher.py must support first-3s /19 CTA bridge",
        )
        proc = run_cmd(
            ["python3", "-m", "unittest", "ecoback_shorts/test_tiktok_api_publisher.py"],
            cwd=AGI_SITE,
            env_overrides={"PYTHONPATH": "."},
            timeout=20,
        )
        self.assertEqual(
            proc.returncode,
            0,
            f"[F16] ecoback_shorts/test_tiktok_api_publisher.py failed:\n{proc.stdout}\n{proc.stderr}",
        )

    def test_f16_fleet_demo_media_selftest_and_video_object_jsonld(self) -> None:
        src = read_text_required(FLEET_DEMO_MEDIA, self, feature="F16", desc="fleet_demo_media.py ($0 demo + VideoObject)")
        self.assertIn(
            "VideoObject",
            src,
            "[F16] tools/fleet/fleet_demo_media.py must generate Schema.org VideoObject JSON-LD",
        )
        run_python_script(FLEET_DEMO_MEDIA, ["--selftest"], tc=self, feature="F16")


if __name__ == "__main__":
    unittest.main()
