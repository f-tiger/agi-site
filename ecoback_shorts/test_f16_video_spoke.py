import io
import json
import os
import subprocess
import tempfile
import unittest
import urllib.error
import urllib.request
from pathlib import Path
from unittest import mock

from PIL import Image

from ecoback_shorts.creative_packs import (
    CREATIVE_PACKS,
    SITE_BRAND_TILE_RGB,
    format_first3s_cta_badge,
    get_creative_pack,
    render_hook_variant,
)
from ecoback_shorts.hybrid_renderer import FORMAT_SKINS, render_hook_top_overlay
from ecoback_shorts.tiktok_api_publisher import (
    TIKTOK_MAX_CAPTION_LEN,
    TikTokApiError,
    _CloudflareSameHostRedirectHandler,
    build_cloudflare_kv_value_url,
    format_tiktok_shortcode_cta_bridge,
    init_direct_post,
    read_refresh_token_from_cloudflare_kv,
    refresh_tiktok_access_token,
    resolve_cloudflare_kv_config,
    resolve_tiktok_credentials,
    sync_rotated_refresh_token_to_github_secret,
    validate_tiktok_shortcode_cta_bridge,
    write_refresh_token_to_cloudflare_kv,
)
from ecoback_shorts.tiktok_exporter import (
    _render_tk_s1a_overlay,
    verify_tiktok_safe_zone_png,
)


def _opaque_bbox_pil(png: Path, min_alpha: int = 200) -> tuple[int, int, int, int]:
    im = Image.open(png).convert("RGBA")
    mask = im.getchannel("A").point(lambda a: 255 if a >= min_alpha else 0)
    b = mask.getbbox()
    assert b is not None, f"Empty overlay: {png}"
    return b[0], b[1], b[2] - 1, b[3] - 1


def _brand_tile_pixel_count(png: Path) -> int:
    im = Image.open(png).convert("RGBA").crop((560, 130, 905, 182))
    pixels = im.get_flattened_data() if hasattr(im, "get_flattened_data") else im.getdata()
    r0, g0, b0 = SITE_BRAND_TILE_RGB
    return sum(
        1
        for r, g, b, a in pixels
        if a >= 200 and abs(r - r0) <= 18 and abs(g - g0) <= 18 and abs(b - b0) <= 18
    )


class _MockResp:
    def __init__(self, status_code: int, payload: dict):
        self.status_code = status_code
        self._payload = payload
        self.text = json.dumps(payload)

    def json(self):
        return self._payload


class TestF16VideoSpoke(unittest.TestCase):
    def test_first3s_cta_badge_formats_with_and_without_short_code(self):
        self.assertEqual(format_first3s_cta_badge({}), "RECHNER: getecoback.com/go")
        self.assertEqual(
            format_first3s_cta_badge({"short_code": "#K12"}),
            "RECHNER: getecoback.com/go · #K12",
        )
        self.assertEqual(
            format_first3s_cta_badge({"go_code": "TCO-26"}),
            "RECHNER: getecoback.com/go · #TCO-26",
        )

    def test_first3s_cta_overlay_stays_inside_tiktok_and_shorts_safe_zones(self):
        meta = {
            "hook_headline": "10 °C Keller: Kompressor oder Adsorption?",
            "midpoint_badge_kicker": "10 °C KELLER-CHECK",
            "midpoint_badge_hero": "1,97 L/Tag",
            "short_code": "K10",
        }
        with tempfile.TemporaryDirectory() as tmp:
            tdir = Path(tmp)
            # 1. TikTok Scene 1A overlay MUST strictly satisfy TikTok safe zone
            tk_s1a = tdir / "tk_s1a.png"
            _render_tk_s1a_overlay(meta, angle_index=0, out_png=tk_s1a)
            res = verify_tiktok_safe_zone_png(tk_s1a)
            self.assertTrue(res["ok"])
            self.assertGreaterEqual(res["top_clearance_px"], 130)
            self.assertGreaterEqual(res["right_clearance_px"], 140)
            self.assertGreaterEqual(res["bottom_clearance_px"], 280)

            # 2. YouTube Shorts fallback hook overlay & creative pack variants render cleanly
            yt_hook = tdir / "yt_hook.png"
            render_hook_top_overlay(meta, angle_index=1, out_png=yt_hook)
            self.assertTrue(yt_hook.is_file() and yt_hook.stat().st_size > 1000)

            for idx in range(4):
                out_p = tdir / f"pack_{idx}.png"
                render_hook_variant(meta, FORMAT_SKINS[idx], get_creative_pack(idx), out_p)
                self.assertTrue(out_p.is_file() and out_p.stat().st_size > 1000)

    def test_tiktok_direct_post_honors_2200_char_v2_title_limit(self):
        captured = {}

        class _Sess:
            def post(self, url, headers=None, data=None, timeout=30):
                captured["body"] = json.loads(data.decode("utf-8"))
                return _MockResp(200, {"error": {"code": "ok"}, "data": {"publish_id": "pub_123", "upload_url": "https://upload.example"}})

        long_caption = "A" * 240
        init_direct_post(
            "tok",
            caption=long_caption,
            source_info={"source": "FILE_UPLOAD", "video_size": 100, "chunk_size": 100, "total_chunk_count": 1},
            session=_Sess(),
        )
        self.assertEqual(TIKTOK_MAX_CAPTION_LEN, 2200)
        self.assertEqual(len(captured["body"]["post_info"]["title"]), 240)

    def test_rotated_refresh_token_syncs_via_stdin_without_argv_leak(self):
        seen = {}

        def _fake_run(cmd, *, input=None, text=None, capture_output=None, timeout=None, env=None, check=None):
            seen["cmd"] = cmd
            seen["stdin"] = input
            seen["has_gh_token"] = bool((env or {}).get("GH_TOKEN"))
            return subprocess.CompletedProcess(cmd, 0, stdout="", stderr="")

        res = sync_rotated_refresh_token_to_github_secret(
            "rft_rotated_secret_xyz",
            repo="f-tiger/agi-site",
            pat="ghp_mock_pat",
            run_fn=_fake_run,
        )
        self.assertTrue(res["synced"])
        self.assertEqual(seen["cmd"], ["gh", "secret", "set", "TIKTOK_REFRESH_TOKEN", "--repo", "f-tiger/agi-site"])
        self.assertNotIn("rft_rotated_secret_xyz", " ".join(seen["cmd"]))
        self.assertEqual(seen["stdin"], "rft_rotated_secret_xyz")
        self.assertTrue(seen["has_gh_token"])

        # Also verify refresh_tiktok_access_token triggers sync only on rotation
        class _RefreshSess:
            def post(self, url, headers=None, data=None, timeout=30):
                return _MockResp(
                    200,
                    {
                        "access_token": "act_new",
                        "refresh_token": "rft_new_rotated",
                        "open_id": "oid_1",
                        "scope": "video.upload,video.publish",
                        "expires_in": 86400,
                    },
                )

        with mock.patch(
            "ecoback_shorts.tiktok_api_publisher.sync_rotated_refresh_token_to_github_secret",
            return_value={"synced": True, "reason": "ok"},
        ) as m_sync:
            out = refresh_tiktok_access_token(
                "ck",
                "cs",
                "rft_old",
                session=_RefreshSess(),
                local_env_path=None,
            )
            self.assertTrue(out["refresh_token_rotated"])
            self.assertTrue(out["github_secret_synced"])
            m_sync.assert_called_once_with("rft_new_rotated")

    def test_first3s_cta_badge_and_bridge_for_numeric_short_codes_19_and_7(self):
        self.assertEqual(
            format_first3s_cta_badge({"short_code": "19"}),
            "RECHNER: getecoback.com/19 · #19",
        )
        self.assertEqual(
            format_first3s_cta_badge({"short_code": "7"}),
            "RECHNER: getecoback.com/7 · #07",
        )
        self.assertEqual(
            format_first3s_cta_badge({"short_code": "07"}),
            "RECHNER: getecoback.com/7 · #07",
        )
        self.assertEqual(
            format_first3s_cta_badge({"short_code": "0"}),
            "RECHNER: getecoback.com/go",
        )

        bridge19 = format_tiktok_shortcode_cta_bridge("19")
        self.assertEqual(bridge19["path"], "/19")
        self.assertEqual(bridge19["short_url"], "getecoback.com/19")
        self.assertEqual(bridge19["full_url"], "https://getecoback.com/19")
        self.assertEqual(bridge19["first3s_badge"], "RECHNER: getecoback.com/19 · #19")

        bridge_go = format_tiktok_shortcode_cta_bridge(None)
        self.assertEqual(bridge_go["path"], "/go")
        self.assertEqual(bridge_go["full_url"], "https://getecoback.com/go")

        self.assertEqual(validate_tiktok_shortcode_cta_bridge("/19"), "https://getecoback.com/19")
        self.assertEqual(validate_tiktok_shortcode_cta_bridge("getecoback.com/19"), "https://getecoback.com/19")
        self.assertEqual(validate_tiktok_shortcode_cta_bridge("https://getecoback.com/go"), "https://getecoback.com/go")
        for bad in (
            "https://thedollscout.com/19",
            "https://getecoback.com/en/19",
            "https://getecoback.com/au/19",
            "https://getecoback.com/0",
            "/../etc/passwd",
        ):
            with self.assertRaises(ValueError):
                validate_tiktok_shortcode_cta_bridge(bad)

    def test_scene1a_pillow_alpha_bbox_strictly_below_1290_and_1300_across_all_5_packs(self):
        with tempfile.TemporaryDirectory() as tmp:
            tdir = Path(tmp)
            for code in ("19", "7"):
                meta = {
                    "hook_headline": "440 W vs 136 W: 3 Jahre Stromkosten im Keller",
                    "midpoint_badge_kicker": "STROMKOSTEN-CHECK",
                    "midpoint_badge_hero": "360 EUR",
                    "short_code": code,
                }
                yt_hook = tdir / f"yt_hook_{code}.png"
                render_hook_top_overlay(meta, angle_index=0, out_png=yt_hook)
                x0, y0, x1, y1 = _opaque_bbox_pil(yt_hook, min_alpha=200)
                self.assertGreaterEqual(y0, 120)
                self.assertLess(y1, 1290)
                self.assertLess(y1, 1300)
                self.assertLess(x1, 940)
                self.assertGreater(_brand_tile_pixel_count(yt_hook), 600)

                for idx, pack in enumerate(CREATIVE_PACKS):
                    out_p = tdir / f"pack_{code}_{idx}.png"
                    render_hook_variant(meta, FORMAT_SKINS[idx % len(FORMAT_SKINS)], pack, out_p)
                    px0, py0, px1, py1 = _opaque_bbox_pil(out_p, min_alpha=200)
                    self.assertGreaterEqual(py0, 120)
                    self.assertLess(py1, 1290, f"pack {pack['id']} code={code} y1={py1} must stay < 1290")
                    self.assertLess(py1, 1300, f"pack {pack['id']} code={code} y1={py1} must stay < 1300")
                    if pack.get("hook_style") != "warning_tape":
                        self.assertLess(px1, 940, f"pack {pack['id']} code={code} x1={px1} must stay < 940")
                    self.assertGreater(_brand_tile_pixel_count(out_p), 600)

    def test_cloudflare_kv_config_validation_redirect_block_and_get_put_roundtrip(self):
        # Graceful no-op when unset
        with mock.patch.dict(os.environ, {}, clear=True):
            self.assertIsNone(resolve_cloudflare_kv_config())
            r_un = read_refresh_token_from_cloudflare_kv()
            w_un = write_refresh_token_to_cloudflare_kv("rft_any")
            self.assertFalse(r_un["ok"])
            self.assertFalse(r_un["configured"])
            self.assertFalse(w_un["synced"])
            self.assertFalse(w_un["configured"])

        # Supports both CLOUDFLARE_TIKTOK_KV_NAMESPACE_ID and TIKTOK_KV_NAMESPACE_ID
        cfg_a = resolve_cloudflare_kv_config(
            {
                "CLOUDFLARE_ACCOUNT_ID": "acc12345678",
                "CLOUDFLARE_API_TOKEN": "cf_tok_secret_aaa",
                "CLOUDFLARE_TIKTOK_KV_NAMESPACE_ID": "ns12345678",
            }
        )
        cfg_b = resolve_cloudflare_kv_config(
            {
                "CLOUDFLARE_ACCOUNT_ID": "acc12345678",
                "CLOUDFLARE_API_TOKEN": "cf_tok_secret_bbb",
                "TIKTOK_KV_NAMESPACE_ID": "ns87654321",
            }
        )
        self.assertIsNotNone(cfg_a)
        self.assertEqual(cfg_a["namespace_id"], "ns12345678")
        self.assertIsNotNone(cfg_b)
        self.assertEqual(cfg_b["namespace_id"], "ns87654321")

        # Strict ID/key validation blocks traversal
        url = build_cloudflare_kv_value_url("acc12345678", "ns12345678", "tiktok_refresh_token")
        self.assertTrue(url.startswith("https://api.cloudflare.com/client/v4/accounts/acc12345678/storage/kv/namespaces/ns12345678/values/"))
        with self.assertRaises(ValueError):
            build_cloudflare_kv_value_url("../evil", "ns12345678")
        with self.assertRaises(ValueError):
            build_cloudflare_kv_value_url("acc12345678", "ns12345678", "../secret")

        # Cross-host redirect blocked before leaking Bearer token
        handler = _CloudflareSameHostRedirectHandler()
        cf_req = urllib.request.Request(url, headers={"Authorization": "Bearer cf_tok_secret_aaa"})
        with self.assertRaises(urllib.error.HTTPError) as ctx:
            handler.redirect_request(cf_req, None, 302, "Found", {}, "https://evil.example/steal")
        self.assertEqual(ctx.exception.code, 403)

        # Stdlib urllib opener GET/PUT round-trip + KV-first credential resolution
        kv_store: dict[str, bytes] = {}

        class _FakeUrllibResp(io.BytesIO):
            def __init__(self, body: bytes, status: int = 200):
                super().__init__(body)
                self.status = status

            def __enter__(self):
                return self

            def __exit__(self, *a):
                self.close()

        class _FakeCfOpener:
            def open(self, req, timeout=15):
                self_method = req.get_method()
                assert req.full_url.startswith("https://api.cloudflare.com/client/v4/")
                assert dict(req.header_items()).get("Authorization") == "Bearer cf_tok_secret_aaa"
                if self_method == "PUT":
                    kv_store[req.full_url] = req.data or b""
                    return _FakeUrllibResp(json.dumps({"success": True}).encode("utf-8"), 200)
                if self_method == "GET":
                    if req.full_url not in kv_store:
                        raise urllib.error.HTTPError(req.full_url, 404, "Not Found", {}, io.BytesIO(b""))
                    return _FakeUrllibResp(kv_store[req.full_url], 200)
                raise AssertionError(self_method)

        opener = _FakeCfOpener()
        w_res = write_refresh_token_to_cloudflare_kv("rft_kv_latest_999", kv_config=cfg_a, opener=opener)
        self.assertTrue(w_res["synced"])
        self.assertNotIn("rft_kv_latest_999", json.dumps(w_res))
        self.assertNotIn("cf_tok_secret_aaa", json.dumps(w_res))

        r_res = read_refresh_token_from_cloudflare_kv(kv_config=cfg_a, opener=opener)
        self.assertTrue(r_res["ok"])
        self.assertEqual(r_res["token"], "rft_kv_latest_999")

        with mock.patch.dict(
            os.environ,
            {
                "TIKTOK_CLIENT_KEY": "ck_1",
                "TIKTOK_CLIENT_SECRET": "cs_1",
                "TIKTOK_REFRESH_TOKEN": "rft_stale_env",
            },
            clear=True,
        ):
            creds = resolve_tiktok_credentials(Path("/nonexistent/.env.tiktok.local"), kv_config=cfg_a, kv_opener=opener)
            self.assertEqual(creds["refresh_token"], "rft_kv_latest_999")

    def test_invalid_grant_retries_once_from_cloudflare_kv_and_redacts_secrets_on_failure(self):
        cfg = {
            "account_id": "acc12345678",
            "api_token": "cf_api_secret_xyz",
            "namespace_id": "ns12345678",
            "key": "tiktok_refresh_token",
        }
        kv_state = {"val": "rft_fresh_from_kv", "puts": []}

        class _KvSess:
            def get(self, url, headers=None, timeout=15):
                return _MockResp(200, {"refresh_token": kv_state["val"]})

            def put(self, url, headers=None, data=None, timeout=15):
                kv_state["puts"].append(data.decode("utf-8") if isinstance(data, bytes) else str(data))
                return _MockResp(200, {"success": True})

        calls = []

        class _RecoveringOAuthSess:
            def post(self, url, headers=None, data=None, timeout=30):
                calls.append(data["refresh_token"])
                if data["refresh_token"] == "rft_stale_seed":
                    return _MockResp(400, {"error": "invalid_grant", "error_description": "stale token"})
                return _MockResp(
                    200,
                    {
                        "access_token": "act_recovered",
                        "refresh_token": "rft_rotated_v3",
                        "open_id": "oid_1",
                        "scope": "video.publish",
                        "expires_in": 86400,
                    },
                )

        res = refresh_tiktok_access_token(
            "ck_live",
            "cs_super_secret",
            "rft_stale_seed",
            session=_RecoveringOAuthSess(),
            local_env_path=None,
            sync_github_secret=False,
            sync_cloudflare_kv=True,
            kv_config=cfg,
            kv_session=_KvSess(),
        )
        self.assertEqual(calls, ["rft_stale_seed", "rft_fresh_from_kv"])
        self.assertTrue(res["retried_from_cloudflare_kv"])
        self.assertTrue(res["refresh_token_rotated"])
        self.assertTrue(res["cloudflare_kv_synced"])
        self.assertEqual(kv_state["puts"], ["rft_rotated_v3"])

        # Double invalid_grant MUST NOT loop (>2 calls) and MUST redact secrets from TikTokApiError
        fail_calls = []

        class _AlwaysFailOAuthSess:
            def post(self, url, headers=None, data=None, timeout=30):
                fail_calls.append(data["refresh_token"])
                return _MockResp(
                    400,
                    {
                        "error": "invalid_grant",
                        "error_description": "rejected cs_super_secret and rft_fresh_from_kv",
                    },
                )

        with self.assertRaises(TikTokApiError) as err_ctx:
            refresh_tiktok_access_token(
                "ck_live",
                "cs_super_secret",
                "rft_stale_seed",
                session=_AlwaysFailOAuthSess(),
                local_env_path=None,
                sync_github_secret=False,
                sync_cloudflare_kv=True,
                kv_config=cfg,
                kv_session=_KvSess(),
            )
        self.assertEqual(len(fail_calls), 2, "must retry at most once from KV")
        msg = str(err_ctx.exception)
        self.assertNotIn("cs_super_secret", msg)
        self.assertNotIn("rft_fresh_from_kv", msg)
        self.assertNotIn("cf_api_secret_xyz", msg)
        self.assertIn("[REDACTED]", msg)

    def test_stale_cloudflare_kv_token_recovers_from_env_seed_and_overwrites_kv(self):
        cfg = {
            "account_id": "acc12345678",
            "api_token": "cf_api_secret_xyz",
            "namespace_id": "ns12345678",
            "key": "tiktok_refresh_token",
        }
        kv_state = {"val": "rft_stale_prod_in_kv", "puts": []}

        class _KvSess:
            def get(self, url, headers=None, timeout=15):
                return _MockResp(200, {"refresh_token": kv_state["val"]})

            def put(self, url, headers=None, data=None, timeout=15):
                kv_state["puts"].append(data.decode("utf-8") if isinstance(data, bytes) else str(data))
                return _MockResp(200, {"success": True})

        calls = []

        class _SandboxSwitchSess:
            def post(self, url, headers=None, data=None, timeout=30):
                calls.append(data["refresh_token"])
                if data["refresh_token"] == "rft_stale_prod_in_kv":
                    return _MockResp(400, {"error": "invalid_grant", "error_description": "wrong app"})
                return _MockResp(
                    200,
                    {
                        "access_token": "act_sandbox_ok",
                        "refresh_token": "rft_new_sandbox_seed",
                        "open_id": "oid_sandbox",
                        "scope": "user.info.basic,video.upload,video.publish",
                        "expires_in": 86400,
                    },
                )

        with mock.patch.dict(os.environ, {"TIKTOK_REFRESH_TOKEN": "rft_new_sandbox_seed"}, clear=False):
            res = refresh_tiktok_access_token(
                "sbaw0q5d9t43026tgi",
                "sandbox_secret",
                "rft_stale_prod_in_kv",
                session=_SandboxSwitchSess(),
                local_env_path=None,
                sync_github_secret=False,
                sync_cloudflare_kv=True,
                kv_config=cfg,
                kv_session=_KvSess(),
            )
        self.assertEqual(calls, ["rft_stale_prod_in_kv", "rft_new_sandbox_seed"])
        self.assertTrue(res["repaired_stale_cloudflare_kv"])
        self.assertTrue(res["cloudflare_kv_synced"])
        self.assertEqual(kv_state["puts"], ["rft_new_sandbox_seed"])


if __name__ == "__main__":
    unittest.main()
