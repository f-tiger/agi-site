from __future__ import annotations

import hashlib
from http.server import BaseHTTPRequestHandler, HTTPServer
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import threading
import unittest

THIS_DIR = Path(__file__).resolve().parent
AGI_SITE_ROOT = THIS_DIR.parent
if str(AGI_SITE_ROOT) not in sys.path:
    sys.path.insert(0, str(AGI_SITE_ROOT))

from ecoback_shorts.partner_spotlight import (  # noqa: E402
    DAILY_SHORTS_TOTAL_SLOTS,
    HARD_MAX_PARTNER_SLOTS_PER_DAY,
    PINNED_COMMENT_PREFIX,
    VIDEO_OVERLAY_LABEL,
    compute_german_payback_facts,
    compute_gs1_mod10_check_digit,
    is_valid_gtin14,
    record_partner_spotlight,
    select_partner_short_payload,
)

GETECOBACK_ROOT = AGI_SITE_ROOT / "sites" / "getecoback"
INITIAL_BRANDS_JSON_PATH = GETECOBACK_ROOT / "data" / "verified-dpp-brands.json"
SYNC_SCRIPT_PATH = GETECOBACK_ROOT / "scripts" / "sync-verified-dpp.mjs"
BADGE_TSX_PATH = GETECOBACK_ROOT / "components" / "VerifiedDppBadge.tsx"


def _make_gtin14(prefix13: str) -> str:
    return f"{prefix13}{compute_gs1_mod10_check_digit(prefix13)}"


SMB_BRAND_A = {
    "brand": "RheinSpeicher GmbH",
    "model": "BalkonSpeicher LFP-5120",
    "gtin14": _make_gtin14("0426012345001"),
    "capacity_kwh": 5.12,
    "cycle_life": 6000,
    "chemistry": "LiFePO4",
    "dpp_public_url": f"https://id.rheinspeicher.de/01/{_make_gtin14('0426012345001')}/21/RS-2027-001",
    "de_store_utm_url": "https://shop.rheinspeicher.de/products/lfp-5120?utm_source=getecoback&utm_medium=shorts",
}

SMB_BRAND_B = {
    "brand": "AlpenVolt Technik",
    "model": "HeimAkku Kompakt 2560",
    "gtin14": _make_gtin14("0426012345002"),
    "capacity_kwh": 2.56,
    "cycle_life": 5000,
    "chemistry": "LiFePO4",
    "dpp_public_url": f"https://dpp.alpenvolt.de/01/{_make_gtin14('0426012345002')}/21/AV-2027-108",
    "de_store_utm_url": "https://alpenvolt.de/speicher-2560?utm_source=getecoback&utm_medium=shorts",
}

SMB_BRAND_C = {
    "brand": "NordRad Akkuwerk",
    "model": "TourPack 720Wh Trekking",
    "gtin14": _make_gtin14("0426012345003"),
    "capacity_kwh": 0.72,
    "cycle_life": 1200,
    "chemistry": "NMC-811",
    "dpp_public_url": f"https://pass.nordrad-akku.de/01/{_make_gtin14('0426012345003')}/21/NR-720-09",
    "de_store_utm_url": "https://nordrad-akku.de/tourpack-720?utm_source=getecoback&utm_medium=shorts",
}


def _relative_luminance(hex_color: str) -> float:
    clean = hex_color.lstrip("#")
    channels = [int(clean[i : i + 2], 16) / 255.0 for i in (0, 2, 4)]
    lin = [c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4 for c in channels]
    return 0.2126 * lin[0] + 0.7152 * lin[1] + 0.0722 * lin[2]


def _wcag_contrast_ratio(fg_hex: str, bg_hex: str) -> float:
    l1 = _relative_luminance(fg_hex)
    l2 = _relative_luminance(bg_hex)
    lighter, darker = max(l1, l2), min(l1, l2)
    return (lighter + 0.05) / (darker + 0.05)


class TestPartnerSpotlightAndDppBridge(unittest.TestCase):
    def test_initial_verified_dpp_brands_json_is_schema_valid_and_returns_none(self) -> None:
        self.assertTrue(INITIAL_BRANDS_JSON_PATH.is_file(), "verified-dpp-brands.json must exist")
        loaded = json.loads(INITIAL_BRANDS_JSON_PATH.read_text(encoding="utf-8"))
        self.assertEqual(loaded.get("version"), "1.0")
        self.assertIsNone(loaded.get("synced_at"))
        self.assertEqual(loaded.get("items"), [])
        self.assertIsNone(select_partner_short_payload(INITIAL_BRANDS_JSON_PATH, slot_index=0))

    def test_missing_empty_malformed_or_denylisted_feed_returns_none(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tdir = Path(tmp)

            # 1. Missing file -> None
            self.assertIsNone(select_partner_short_payload(tdir / "does-not-exist.json", slot_index=0))

            # 2. Empty items -> None
            empty_path = tdir / "empty.json"
            empty_path.write_text('{"version":"1.0","synced_at":null,"items":[]}', encoding="utf-8")
            self.assertIsNone(select_partner_short_payload(empty_path, slot_index=0))

            # 3. Malformed JSON -> None
            malformed_path = tdir / "malformed.json"
            malformed_path.write_text('{"version":"1.0", "items": [', encoding="utf-8")
            self.assertIsNone(select_partner_short_payload(malformed_path, slot_index=0))

            # 4. Bad GS1 Mod-10 check digit + Tier-1 Enterprise Denylist brands -> None
            bad_gtin = SMB_BRAND_A["gtin14"][:13] + str((int(SMB_BRAND_A["gtin14"][13]) + 1) % 10)
            self.assertFalse(is_valid_gtin14(bad_gtin))

            rejected_only_path = tdir / "rejected.json"
            rejected_only_path.write_text(
                json.dumps(
                    {
                        "version": "1.0",
                        "synced_at": "2026-12-10T12:00:00Z",
                        "items": [
                            {**SMB_BRAND_A, "gtin14": bad_gtin},
                            {
                                **SMB_BRAND_A,
                                "brand": "EcoFlow",
                                "de_store_utm_url": "https://de.ecoflow.com/products/stream",
                            },
                            {
                                **SMB_BRAND_B,
                                "brand": "Sigenergy",
                                "de_store_utm_url": "https://sigenergy.com/de",
                            },
                            {
                                **SMB_BRAND_C,
                                "brand": "Anker SOLIX",
                                "de_store_utm_url": "https://ankersolix.com/de",
                            },
                        ],
                    }
                ),
                encoding="utf-8",
            )
            self.assertIsNone(select_partner_short_payload(rejected_only_path, slot_index=0))

    def test_daily_slot_cap_enforces_at_most_one_of_three_daily_shorts_slots(self) -> None:
        self.assertEqual(DAILY_SHORTS_TOTAL_SLOTS, 3)
        self.assertEqual(HARD_MAX_PARTNER_SLOTS_PER_DAY, 1)

        with tempfile.TemporaryDirectory() as tmp:
            brands_path = Path(tmp) / "verified-dpp-brands.json"
            brands_path.write_text(
                json.dumps({"version": "1.0", "synced_at": "2026-12-10T12:00:00Z", "items": [SMB_BRAND_A, SMB_BRAND_B]}),
                encoding="utf-8",
            )

            daily_results = [
                select_partner_short_payload(brands_path, slot_index=slot, max_partner_slots_per_day=1)
                for slot in range(DAILY_SHORTS_TOTAL_SLOTS)
            ]
            non_none = [r for r in daily_results if r is not None]
            self.assertEqual(len(non_none), 1, "At most 1 of the 3 daily Shorts slots may carry a partner spotlight")
            self.assertIsNotNone(daily_results[0])
            self.assertIsNone(daily_results[1])
            self.assertIsNone(daily_results[2])

            # Even if caller attempts max_partner_slots_per_day=3, statutory hard ceiling clamps to 1
            clamped_results = [
                select_partner_short_payload(brands_path, slot_index=slot, max_partner_slots_per_day=3)
                for slot in range(DAILY_SHORTS_TOTAL_SLOTS)
            ]
            self.assertEqual(len([r for r in clamped_results if r is not None]), 1)

            # Zero cap or out-of-range / boolean slot indices return None
            self.assertIsNone(select_partner_short_payload(brands_path, slot_index=0, max_partner_slots_per_day=0))
            self.assertIsNone(select_partner_short_payload(brands_path, slot_index=-1))
            self.assertIsNone(select_partner_short_payload(brands_path, slot_index=3))
            self.assertIsNone(select_partner_short_payload(brands_path, slot_index=True))  # type: ignore[arg-type]

    def test_mandatory_german_uwg_mstv_commercial_disclosure_markers(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            brands_path = Path(tmp) / "verified-dpp-brands.json"
            brands_path.write_text(
                json.dumps({"version": "1.0", "synced_at": "2026-12-10T12:00:00Z", "items": [SMB_BRAND_A]}),
                encoding="utf-8",
            )

            payload = select_partner_short_payload(brands_path, slot_index=0)
            self.assertIsNotNone(payload)
            assert payload is not None

            self.assertEqual(payload["video_overlay_label"], VIDEO_OVERLAY_LABEL)
            self.assertEqual(payload["video_overlay_label"], "Anzeige")

            pinned = payload["pinned_comment"]
            self.assertTrue(
                pinned.startswith(PINNED_COMMENT_PREFIX),
                f"Pinned comment must start with '{PINNED_COMMENT_PREFIX}', got: {pinned!r}",
            )
            self.assertTrue(
                pinned.startswith(f"Anzeige / Partner-Link: {SMB_BRAND_A['de_store_utm_url']}"),
                "Pinned comment must wrap de_store_utm_url immediately after the statutory prefix",
            )
            self.assertIn(f"EU-DPP Datenblatt: {SMB_BRAND_A['dpp_public_url']}", pinned)

    def test_objective_german_payback_calculation_and_rotation_across_smb_brands(self) -> None:
        facts = compute_german_payback_facts(
            SMB_BRAND_A,
            german_tariff_eur_per_kwh=0.34,
            usable_dod=0.90,
            roundtrip_efficiency=0.92,
            reference_annual_cycles=220,
        )
        self.assertEqual(facts["capacity_kwh"], 5.12)
        self.assertEqual(facts["cycle_life"], 6000)
        self.assertEqual(facts["german_tariff_eur_per_kwh"], 0.34)
        self.assertAlmostEqual(facts["nominal_lifetime_throughput_kwh"], 30720.0, places=2)
        self.assertAlmostEqual(facts["usable_cycle_kwh"], round(5.12 * 0.90 * 0.92, 4), places=4)
        self.assertAlmostEqual(facts["usable_lifetime_throughput_kwh"], round(5.12 * 6000 * 0.90 * 0.92, 2), places=2)
        self.assertAlmostEqual(
            facts["cycle_amortized_storage_value_eur"],
            round(facts["usable_lifetime_throughput_kwh"] * 0.34, 2),
            places=2,
        )
        # Never fabricate unprovided retail prices or payback promises
        self.assertIsNone(facts["retail_price_eur"])
        self.assertIsNone(facts["simple_payback_years"])

        with tempfile.TemporaryDirectory() as tmp:
            tdir = Path(tmp)
            brands_path = tdir / "verified-dpp-brands.json"
            history_path = tdir / "published_history.json"
            brands_path.write_text(
                json.dumps(
                    {
                        "version": "1.0",
                        "synced_at": "2026-12-10T12:00:00Z",
                        "items": [SMB_BRAND_A, SMB_BRAND_B, SMB_BRAND_C],
                    }
                ),
                encoding="utf-8",
            )

            picked_brands: list[str] = []
            for day in range(6):
                chosen = select_partner_short_payload(
                    brands_path,
                    slot_index=0,
                    max_partner_slots_per_day=1,
                    history_path=history_path,
                )
                self.assertIsNotNone(chosen)
                assert chosen is not None
                picked_brands.append(chosen["brand"])
                record_partner_spotlight(
                    history_path,
                    chosen,
                    published_at=f"2026-12-{10 + day:02d}T09:00:00+00:00",
                )

            self.assertEqual(
                picked_brands,
                [
                    "RheinSpeicher GmbH",
                    "AlpenVolt Technik",
                    "NordRad Akkuwerk",
                    "RheinSpeicher GmbH",
                    "AlpenVolt Technik",
                    "NordRad Akkuwerk",
                ],
                "Partner spotlight selector must rotate deterministically across all verified SMB brands",
            )

    def test_sync_verified_dpp_mjs_atomic_write_and_enterprise_denylist(self) -> None:
        self.assertTrue(SYNC_SCRIPT_PATH.is_file(), "sync-verified-dpp.mjs must exist")

        with tempfile.TemporaryDirectory() as tmp:
            out_file = Path(tmp) / "verified-dpp-brands.json"
            bad_gtin = SMB_BRAND_C["gtin14"][:13] + str((int(SMB_BRAND_C["gtin14"][13]) + 1) % 10)

            upstream_payload = {
                "version": "1.0",
                "generated_at": "2026-12-10T12:15:00Z",
                "items": [
                    SMB_BRAND_A,
                    {
                        **SMB_BRAND_B,
                        "brand": "EcoFlow Europe",
                        "de_store_utm_url": "https://de.ecoflow.com/stream",
                    },
                    {
                        **SMB_BRAND_B,
                        "brand": "Jackery DE",
                        "de_store_utm_url": "https://de.jackery.com/explorer",
                    },
                    {
                        **SMB_BRAND_C,
                        "gtin14": bad_gtin,
                    },
                    SMB_BRAND_B,
                ],
            }

            node_code = f"""
import {{ syncVerifiedDppFeed }} from {json.dumps(SYNC_SCRIPT_PATH.as_uri())};

const mockPayload = {json.dumps(upstream_payload)};
const res = await syncVerifiedDppFeed({{
  feedUrl: "https://siteready.agiscorecard.com/api/public/verified-dpp-feed",
  outputPath: {json.dumps(str(out_file))},
  nowIso: "2026-12-10T12:20:00.000Z",
  fetchFn: async () => new Response(JSON.stringify(mockPayload), {{
    status: 200,
    headers: {{ "content-type": "application/json" }},
  }}),
}});
process.stdout.write(JSON.stringify(res));
"""
            proc = subprocess.run(
                ["node", "--input-type=module", "-e", node_code],
                capture_output=True,
                text=True,
                check=True,
            )
            result = json.loads(proc.stdout)
            self.assertTrue(result["ok"])
            self.assertEqual(result["itemCount"], 2)
            self.assertEqual(result["rejectedCount"], 3)

            written = json.loads(out_file.read_text(encoding="utf-8"))
            self.assertEqual(written["version"], "1.0")
            self.assertEqual(written["synced_at"], "2026-12-10T12:20:00.000Z")
            self.assertEqual([i["brand"] for i in written["items"]], ["RheinSpeicher GmbH", "AlpenVolt Technik"])

            # Verify zero leftover sibling .tmp files after atomic rename
            tmp_leftovers = list(Path(tmp).glob("*.tmp"))
            self.assertEqual(tmp_leftovers, [])

    def test_sync_verified_dpp_mjs_retains_last_known_good_on_network_failure(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tdir = Path(tmp)
            out_file = tdir / "verified-dpp-brands.json"
            last_known_good = {
                "version": "1.0",
                "synced_at": "2026-12-09T18:00:00.000Z",
                "items": [SMB_BRAND_A],
            }
            out_file.write_text(json.dumps(last_known_good, indent=2) + "\n", encoding="utf-8")
            baseline_bytes = out_file.read_bytes()
            baseline_sha256 = hashlib.sha256(baseline_bytes).hexdigest()

            # 1. Test CLI invocation against local HTTP server returning 503 + malformed JSON
            mode = {"kind": "503"}

            class _FaultHandler(BaseHTTPRequestHandler):
                def do_GET(self) -> None:  # noqa: N802
                    if mode["kind"] == "503":
                        self.send_response(503)
                        self.end_headers()
                        self.wfile.write(b"Upstream unavailable")
                    elif mode["kind"] == "malformed":
                        self.send_response(200)
                        self.send_header("Content-Type", "application/json")
                        self.end_headers()
                        self.wfile.write(b'{"version":"1.0","items":[TRUNCATED')

                def log_message(self, format: str, *args: object) -> None:  # noqa: A002
                    return

            server = HTTPServer(("127.0.0.1", 0), _FaultHandler)
            port = server.server_address[1]
            thread = threading.Thread(target=server.serve_forever, daemon=True)
            thread.start()
            try:
                for fault_kind in ("503", "malformed"):
                    mode["kind"] = fault_kind
                    cli_proc = subprocess.run(
                        [
                            "node",
                            str(SYNC_SCRIPT_PATH),
                            "--feed-url",
                            f"http://127.0.0.1:{port}/api/public/verified-dpp-feed",
                            "--output",
                            str(out_file),
                            "--timeout-ms",
                            "1500",
                        ],
                        capture_output=True,
                        text=True,
                        check=False,
                    )
                    self.assertNotEqual(cli_proc.returncode, 0)
                    cli_res = json.loads(cli_proc.stdout.strip())
                    self.assertFalse(cli_res["ok"])
                    self.assertTrue(cli_res["retainedLastKnownGood"])
                    self.assertEqual(hashlib.sha256(out_file.read_bytes()).hexdigest(), baseline_sha256)
                    self.assertEqual(list(tdir.glob("*.tmp")), [])
            finally:
                server.shutdown()
                server.server_close()

            # 2. Test AbortController timeout retains last-known-good untouched
            timeout_node_code = f"""
import {{ syncVerifiedDppFeed }} from {json.dumps(SYNC_SCRIPT_PATH.as_uri())};

const res = await syncVerifiedDppFeed({{
  feedUrl: "https://siteready.agiscorecard.com/api/public/verified-dpp-feed",
  outputPath: {json.dumps(str(out_file))},
  timeoutMs: 80,
  fetchFn: (_url, init) => new Promise((_resolve, reject) => {{
    init.signal.addEventListener("abort", () => {{
      const err = new Error("The operation was aborted.");
      err.name = "AbortError";
      reject(err);
    }});
  }}),
}});
process.stdout.write(JSON.stringify(res));
"""
            timeout_proc = subprocess.run(
                ["node", "--input-type=module", "-e", timeout_node_code],
                capture_output=True,
                text=True,
                check=True,
            )
            timeout_res = json.loads(timeout_proc.stdout)
            self.assertFalse(timeout_res["ok"])
            self.assertTrue(timeout_res["retainedLastKnownGood"])
            self.assertIn("timed out", timeout_res["error"])
            self.assertEqual(hashlib.sha256(out_file.read_bytes()).hexdigest(), baseline_sha256)

    def test_verified_dpp_badge_tsx_wcag_aa_and_objective_sorting_neutrality(self) -> None:
        self.assertTrue(BADGE_TSX_PATH.is_file(), "VerifiedDppBadge.tsx must exist")
        source = BADGE_TSX_PATH.read_text(encoding="utf-8")

        self.assertIn("EU-DPP Datenblatt Verifiziert", source)
        self.assertIn('rel="noopener"', source)
        self.assertIn('target="_blank"', source)
        self.assertIn("aria-label", source)
        self.assertIn("minHeight: \"28px\"", source)
        self.assertIn("min-height:28px", source)

        # Verify WCAG 2.2 AA contrast >= 4.5:1 for #065F46 text on #ECFDF5 pill background
        contrast = _wcag_contrast_ratio("#065F46", "#ECFDF5")
        self.assertGreaterEqual(contrast, 4.5, f"Expected >= 4.5:1 WCAG AA contrast, got {contrast:.2f}:1")

        # Execute VerifiedDppBadge.tsx pure HTML helper & sorting-neutrality proof in-memory if TypeScript is available
        ts_module_dir = AGI_SITE_ROOT.parent / "siteready-ai" / "node_modules" / "typescript"
        if ts_module_dir.is_dir():
            eval_script = f"""
import fs from "node:fs";
import vm from "node:vm";
import {{ createRequire }} from "node:module";

const require = createRequire({json.dumps(str(ts_module_dir / "package.json"))});
const ts = require("typescript");
const tsxSource = fs.readFileSync({json.dumps(str(BADGE_TSX_PATH))}, "utf8");
const transpiled = ts.transpileModule(tsxSource, {{
  compilerOptions: {{
    module: ts.ModuleKind.CommonJS,
    jsx: ts.JsxEmit.React,
    target: ts.ScriptTarget.ES2022,
    esModuleInterop: true,
  }},
}}).outputText;

const exportsObj = {{}};
const moduleObj = {{ exports: exportsObj }};
const sandboxRequire = (id) => {{
  if (id === "react") {{
    return {{ createElement: (tag, props, ...children) => ({{ tag, props, children }}) }};
  }}
  throw new Error("Unexpected import: " + id);
}};
vm.runInNewContext(transpiled, {{ exports: exportsObj, module: moduleObj, require: sandboxRequire, URL }});
const mod = moduleObj.exports;

const html = mod.renderVerifiedDppBadgeHtml({{
  dppPublicUrl: {json.dumps(SMB_BRAND_A["dpp_public_url"])},
  gtin14: {json.dumps(SMB_BRAND_A["gtin14"])},
  brand: {json.dumps(SMB_BRAND_A["brand"])},
  model: {json.dumps(SMB_BRAND_A["model"])},
}});

const proof = mod.verifyDppBadgePreservesObjectiveOrder([
  {{
    id: "expensive-with-dpp",
    brand: "RheinSpeicher GmbH",
    model: "LFP-5120",
    priceEur: 1990,
    capacityKwh: 5.12,
    cycleLife: 6000,
    dppPublicUrl: {json.dumps(SMB_BRAND_A["dpp_public_url"])},
    gtin14: {json.dumps(SMB_BRAND_A["gtin14"])},
  }},
  {{
    id: "better-payback-without-dpp",
    brand: "MittelstandSolar",
    model: "Basis-5120",
    priceEur: 1390,
    capacityKwh: 5.12,
    cycleLife: 6000,
    dppPublicUrl: null,
    gtin14: null,
  }},
]);

process.stdout.write(JSON.stringify({{ html, proof }}));
"""
            proc = subprocess.run(
                ["node", "--input-type=module", "-e", eval_script],
                capture_output=True,
                text=True,
                check=True,
            )
            out = json.loads(proc.stdout)
            self.assertIn("EU-DPP Datenblatt Verifiziert", out["html"])
            self.assertIn('rel="noopener"', out["html"])
            self.assertIn('target="_blank"', out["html"])
            self.assertTrue(out["proof"]["orderPreserved"])
            self.assertEqual(
                out["proof"]["baselineIds"],
                ["better-payback-without-dpp", "expensive-with-dpp"],
                "DPP badge must NEVER override objective EUR/kWh & payback sorting order",
            )


if __name__ == "__main__":
    unittest.main()
