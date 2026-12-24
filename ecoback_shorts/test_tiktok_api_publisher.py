"""Unit tests for Official TikTok Content Posting API v2 Publisher & OAuth v2 Setup CLI."""
from __future__ import annotations

import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from ecoback_shorts.tiktok_api_publisher import (
    CREATOR_INFO_URL,
    DIRECT_POST_INIT_URL,
    INBOX_UPLOAD_INIT_URL,
    MULTI_CHUNK_SIZE_BYTES,
    OAUTH_TOKEN_URL,
    PUBLISH_STATUS_URL,
    SINGLE_CHUNK_MAX_BYTES,
    build_source_info,
    compute_tiktok_chunks,
    load_local_tiktok_env,
    publish_tiktok_video,
)
from ecoback_shorts.tiktok_oauth_setup import (
    DEFAULT_REDIRECT_URI,
    build_authorization_url,
    exchange_code_for_tokens,
    extract_code_from_callback,
)


class _FakeResponse:
    def __init__(self, status_code: int = 200, payload: dict | None = None, text: str = "") -> None:
        self.status_code = status_code
        self._payload = payload or {}
        self.text = text or json.dumps(self._payload)

    def json(self) -> dict:
        return self._payload


class _FakeTikTokSession:
    """Mock HTTP session recording all OAuth, Init, Chunk PUT, and Status Fetch requests."""

    def __init__(self, *, unaudited_direct_post: bool = False, rotate_refresh_token: bool = False) -> None:
        self.unaudited_direct_post = unaudited_direct_post
        self.rotate_refresh_token = rotate_refresh_token
        self.posts: list[tuple[str, dict, object]] = []
        self.puts: list[tuple[str, dict, bytes]] = []

    def post(self, url: str, headers: dict | None = None, data: object = None, timeout: int = 30) -> _FakeResponse:
        self.posts.append((url, headers or {}, data))
        if url == OAUTH_TOKEN_URL:
            form = data if isinstance(data, dict) else {}
            next_rt = "rft_rotated_9999" if self.rotate_refresh_token else str(form.get("refresh_token") or "rft_initial_1111")
            return _FakeResponse(
                200,
                {
                    "open_id": "open_ecoback_de_01",
                    "scope": "user.info.basic,video.publish,video.upload",
                    "access_token": "act_fresh_24h_token",
                    "expires_in": 86400,
                    "refresh_token": next_rt,
                    "refresh_expires_in": 31536000,
                    "token_type": "Bearer",
                },
            )
        if url == CREATOR_INFO_URL:
            return _FakeResponse(
                200,
                {
                    "data": {
                        "creator_username": "ecobackde",
                        "creator_nickname": "EcoBack Deutschland",
                        "privacy_level_options": ["PUBLIC_TO_EVERYONE", "MUTUAL_FOLLOW_FRIENDS", "SELF_ONLY"],
                    },
                    "error": {"code": "ok", "message": ""},
                },
            )
        if url == DIRECT_POST_INIT_URL:
            if self.unaudited_direct_post:
                return _FakeResponse(
                    403,
                    {
                        "data": {},
                        "error": {
                            "code": "unaudited_client_can_only_post_to_private_accounts",
                            "message": "Unaudited clients can only post to private accounts.",
                            "log_id": "log_unaudited_01",
                        },
                    },
                )
            return _FakeResponse(
                200,
                {
                    "data": {
                        "publish_id": "v_pub_direct_001",
                        "upload_url": "https://open-upload.tiktokapis.com/video/?upload_id=direct001",
                    },
                    "error": {"code": "ok", "message": ""},
                },
            )
        if url == INBOX_UPLOAD_INIT_URL:
            return _FakeResponse(
                200,
                {
                    "data": {
                        "publish_id": "v_inbox_draft_002",
                        "upload_url": "https://open-upload.tiktokapis.com/video/?upload_id=inbox002",
                    },
                    "error": {"code": "ok", "message": ""},
                },
            )
        if url == PUBLISH_STATUS_URL:
            raw_body = data.decode("utf-8") if isinstance(data, (bytes, bytearray)) else str(data)
            parsed = json.loads(raw_body)
            pid = parsed.get("publish_id")
            if pid == "v_inbox_draft_002":
                return _FakeResponse(
                    200,
                    {
                        "data": {"status": "SEND_TO_USER_INBOX"},
                        "error": {"code": "ok", "message": ""},
                    },
                )
            return _FakeResponse(
                200,
                {
                    "data": {
                        "status": "PUBLISH_COMPLETE",
                        "publicaly_available_post_id": [7490011223344556677],
                    },
                    "error": {"code": "ok", "message": ""},
                },
            )
        raise AssertionError(f"Unexpected POST url: {url}")

    def put(self, url: str, headers: dict | None = None, data: bytes = b"", timeout: int = 180, allow_redirects: bool = True) -> _FakeResponse:
        assert allow_redirects is False, "upload_video_chunks must pass allow_redirects=False"
        self.puts.append((url, headers or {}, bytes(data)))
        return _FakeResponse(201, {})


class TestTikTokApiPublisher(unittest.TestCase):
    def test_chunk_math_complies_with_tiktok_media_transfer_guide(self) -> None:
        # < 5 MiB -> single whole-file chunk
        small = 4_200_000
        info_small, chunks_small = build_source_info(small)
        self.assertEqual(chunks_small, [(0, small - 1)])
        self.assertEqual(info_small["chunk_size"], small)
        self.assertEqual(info_small["total_chunk_count"], 1)

        # 5 MiB .. 64 MiB (our typical 5.6 MB Short) -> single whole-file chunk
        typical = 5_629_331
        info_typ, chunks_typ = build_source_info(typical)
        self.assertEqual(chunks_typ, [(0, typical - 1)])
        self.assertEqual(info_typ["chunk_size"], typical)
        self.assertEqual(info_typ["total_chunk_count"], 1)

        # Exact 64 MiB boundary -> single chunk
        self.assertEqual(len(compute_tiktok_chunks(SINGLE_CHUNK_MAX_BYTES)), 1)

        # > 64 MiB (e.g., 75 MiB = 7 * 10 MiB where final chunk merges trailing 5 MiB -> 15 MiB)
        large = 75 * 1024 * 1024
        info_large, chunks_large = build_source_info(large)
        self.assertEqual(info_large["chunk_size"], MULTI_CHUNK_SIZE_BYTES)
        self.assertEqual(info_large["total_chunk_count"], 7)
        self.assertEqual(len(chunks_large), 7)
        self.assertEqual(chunks_large[0], (0, MULTI_CHUNK_SIZE_BYTES - 1))
        self.assertEqual(chunks_large[-1], (6 * MULTI_CHUNK_SIZE_BYTES, large - 1))
        final_chunk_len = chunks_large[-1][1] - chunks_large[-1][0] + 1
        self.assertEqual(final_chunk_len, 15 * 1024 * 1024)
        self.assertGreaterEqual(final_chunk_len, 5 * 1024 * 1024)

    def test_oauth_url_and_callback_code_decoding(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            state_file = Path(tmp) / ".tiktok_oauth_state.json"
            url, rec = build_authorization_url(
                "test_client_key_demo",
                redirect_uri=DEFAULT_REDIRECT_URI,
                state="fixed_csrf_state_123",
                state_path=state_file,
            )
            self.assertIn("https://www.tiktok.com/v2/auth/authorize/?", url)
            self.assertIn("client_key=test_client_key_demo", url)
            self.assertIn("redirect_uri=https%3A%2F%2Fgetecoback.com%2F", url)
            self.assertIn("scope=user.info.basic%2Cvideo.publish%2Cvideo.upload", url)
            self.assertEqual(rec["state"], "fixed_csrf_state_123")

            # TikTok callback URLs contain URL-encoded characters like %2A (*) and %21 (!)
            callback = (
                "https://getecoback.com/?code=AwB_demo_code%2A1%21xyz"
                "&scopes=user.info.basic%2Cvideo.publish%2Cvideo.upload"
                "&state=fixed_csrf_state_123"
            )
            decoded_code, state = extract_code_from_callback(callback, expected_state="fixed_csrf_state_123")
            self.assertEqual(decoded_code, "AwB_demo_code*1!xyz")
            self.assertEqual(state, "fixed_csrf_state_123")

            with self.assertRaises(ValueError):
                extract_code_from_callback(callback, expected_state="wrong_state")

            env_file = Path(tmp) / ".env.tiktok.local"
            fake_session = _FakeTikTokSession()
            tok = exchange_code_for_tokens(
                client_key="test_client_key_demo",
                client_secret="test_client_secret_demo",
                code=decoded_code,
                redirect_uri=DEFAULT_REDIRECT_URI,
                session=fake_session,
                local_env_path=env_file,
            )
            self.assertEqual(tok["access_token"], "act_fresh_24h_token")
            saved = load_local_tiktok_env(env_file)
            self.assertEqual(saved["TIKTOK_OPEN_ID"], "open_ecoback_de_01")

    def test_pure_german_isolation_blocks_cross_fleet_before_api_call(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            mp4 = Path(tmp) / "tiktok_final.mp4"
            mp4.write_bytes(b"0" * 1024)
            fake_session = _FakeTikTokSession()
            with self.assertRaises(ValueError):
                publish_tiktok_video(
                    video_path=mp4,
                    caption="Werbung · Eigenes Portal | SiteReady Audit 👉 getecoback.com/go #strom",
                    target_url="https://siteready.agiscorecard.com/",
                    session=fake_session,
                )
            self.assertEqual(len(fake_session.posts), 0)

    def test_direct_post_public_and_rotated_refresh_token_persistence(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            env_file = Path(tmp) / ".env.tiktok.local"
            env_file.write_text(
                "TIKTOK_CLIENT_KEY=dummy_key\n"
                "TIKTOK_CLIENT_SECRET=dummy_secret\n"
                "TIKTOK_REFRESH_TOKEN=rft_old_0001\n",
                encoding="utf-8",
            )
            mp4 = Path(tmp) / "tiktok_final.mp4"
            payload_bytes = b"\x00\x00\x00\x18ftypmp42" + (b"x" * 4096)
            mp4.write_bytes(payload_bytes)

            fake_session = _FakeTikTokSession(unaudited_direct_post=False, rotate_refresh_token=True)
            with patch.dict("os.environ", {}, clear=False):
                res = publish_tiktok_video(
                    video_path=mp4,
                    caption="Werbung · Eigenes Portal | 12°C Keller-Falle prüfen 👉 Mit eigenen Werten prüfen: getecoback.com/go #luftentfeuchter #wäsche #stromsparen",
                    target_url="https://getecoback.com/guide/luftentfeuchter-keller.html",
                    local_env_path=env_file,
                    session=fake_session,
                    sleep_fn=lambda _: None,
                )

            self.assertEqual(res["mode"], "direct_post")
            self.assertEqual(res["privacy_level"], "PUBLIC_TO_EVERYONE")
            self.assertEqual(res["status"], "PUBLISH_COMPLETE")
            self.assertEqual(res["publish_id"], "v_pub_direct_001")
            self.assertTrue(res["refresh_token_rotated"])
            self.assertEqual(load_local_tiktok_env(env_file)["TIKTOK_REFRESH_TOKEN"], "rft_rotated_9999")

            # Verify PUT headers & bytes
            self.assertEqual(len(fake_session.puts), 1)
            _, put_headers, put_body = fake_session.puts[0]
            self.assertEqual(put_headers["Content-Type"], "video/mp4")
            self.assertEqual(put_headers["Content-Range"], f"bytes 0-{len(payload_bytes) - 1}/{len(payload_bytes)}")
            self.assertEqual(put_body, payload_bytes)

    def test_unaudited_app_automatically_falls_back_to_inbox_draft_push(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            env_file = Path(tmp) / ".env.tiktok.local"
            env_file.write_text(
                "TIKTOK_CLIENT_KEY=dummy_key\n"
                "TIKTOK_CLIENT_SECRET=dummy_secret\n"
                "TIKTOK_REFRESH_TOKEN=rft_valid_0002\n",
                encoding="utf-8",
            )
            mp4 = Path(tmp) / "tiktok_final.mp4"
            mp4.write_bytes(b"mp4data" * 500)

            fake_session = _FakeTikTokSession(unaudited_direct_post=True)
            res = publish_tiktok_video(
                video_path=mp4,
                caption="Werbung · Eigenes Portal | Smarte Thermostate: 95 €/Jahr statt 30 % 👉 Mit eigenen Werten prüfen: getecoback.com/go #heizkosten #heizung #stromsparen",
                target_url="https://getecoback.com/guide/smarte-heizkoerperthermostate-lohnen-sich.html",
                local_env_path=env_file,
                session=fake_session,
                sleep_fn=lambda _: None,
            )

            self.assertEqual(res["mode"], "inbox_draft")
            self.assertEqual(res["privacy_level"], "INBOX_DRAFT")
            self.assertEqual(res["status"], "SEND_TO_USER_INBOX")
            self.assertEqual(res["publish_id"], "v_inbox_draft_002")
            self.assertEqual(res["fallback_reason"], "unaudited_client_can_only_post_to_private_accounts")

    def test_switch_tiktok_to_production_rejects_sandbox_and_syncs_secrets(self) -> None:
        from ecoback_shorts.switch_tiktok_to_production import switch_to_production

        with tempfile.TemporaryDirectory() as tmp:
            env_file = Path(tmp) / ".env.tiktok.local"
            fake_session = _FakeTikTokSession()

            with self.assertRaises(ValueError):
                switch_to_production(
                    prod_client_key="sbaw_sandbox_mistake",
                    prod_client_secret="prod_secret_demo",
                    callback_url_or_code="https://getecoback.com/?code=demo",
                    sync_github=False,
                    local_env_path=env_file,
                    session=fake_session,
                )

            with patch("ecoback_shorts.switch_tiktok_to_production._set_gh_secret") as mock_gh:
                report = switch_to_production(
                    prod_client_key="aw_prod_live_key",
                    prod_client_secret="prod_secret_demo",
                    callback_url_or_code="https://getecoback.com/?code=AwB_prod_code%2A1%21u1",
                    sync_github=True,
                    local_env_path=env_file,
                    session=fake_session,
                )
            self.assertTrue(report["public_direct_post_ready"])
            self.assertEqual(report["creator_username"], "ecobackde")
            self.assertEqual(mock_gh.call_count, 3)

    def test_explicit_inbox_mode_skips_direct_post_and_sets_inbox_draft_privacy(self) -> None:
        from ecoback_shorts.tiktok_api_publisher import resolve_tiktok_publish_mode
        from ecoback_shorts.tiktok_oauth_setup import sync_secret_to_github

        self.assertEqual(resolve_tiktok_publish_mode(env={"TIKTOK_PUBLISH_MODE": "inbox"}), "inbox")
        self.assertEqual(resolve_tiktok_publish_mode(env={"TIKTOK_PUBLISH_MODE": "INVALID"}, default="inbox"), "inbox")
        self.assertEqual(resolve_tiktok_publish_mode(env={}, default="auto"), "auto")

        with tempfile.TemporaryDirectory() as tmp:
            env_file = Path(tmp) / ".env.tiktok.local"
            env_file.write_text(
                "TIKTOK_CLIENT_KEY=sbaw0q5d9t43026tgi\n"
                "TIKTOK_CLIENT_SECRET=sandbox_secret_demo\n"
                "TIKTOK_REFRESH_TOKEN=rft_sandbox_001\n",
                encoding="utf-8",
            )
            mp4 = Path(tmp) / "tiktok_final.mp4"
            mp4.write_bytes(b"mp4data" * 500)

            fake_session = _FakeTikTokSession(unaudited_direct_post=True)
            res = publish_tiktok_video(
                video_path=mp4,
                caption="Werbung · Eigenes Portal | Sandbox Inbox Test 👉 getecoback.com/go #stromsparen",
                target_url="https://getecoback.com/guide/luftentfeuchter-keller.html",
                mode="inbox",
                local_env_path=env_file,
                session=fake_session,
                sleep_fn=lambda _: None,
            )

            self.assertEqual(res["mode"], "inbox_draft")
            self.assertEqual(res["privacy_level"], "INBOX_DRAFT")
            self.assertEqual(res["status"], "SEND_TO_USER_INBOX")
            self.assertEqual(res["publish_id"], "v_inbox_draft_002")
            posted_urls = [u for u, _, _ in fake_session.posts]
            self.assertIn(INBOX_UPLOAD_INIT_URL, posted_urls)
            self.assertNotIn(DIRECT_POST_INIT_URL, posted_urls)
            self.assertNotIn(CREATOR_INFO_URL, posted_urls)

        captured: dict[str, object] = {}

        def _fake_run(cmd, *, input=None, capture_output=None, check=None):
            captured["cmd"] = cmd
            captured["stdin"] = input
            return type("P", (), {"returncode": 0})()

        self.assertTrue(
            sync_secret_to_github("TIKTOK_CLIENT_KEY", "sbaw0q5d9t43026tgi", repo="f-tiger/agi-site", run_fn=_fake_run)
        )
        self.assertEqual(captured["cmd"], ["gh", "secret", "set", "TIKTOK_CLIENT_KEY", "-R", "f-tiger/agi-site"])
        self.assertEqual(captured["stdin"], b"sbaw0q5d9t43026tgi")

        from ecoback_shorts.tiktok_api_publisher import TikTokApiError, _validate_tiktok_upload_url

        self.assertEqual(
            _validate_tiktok_upload_url("https://open-upload.tiktokapis.us/upload?upload_id=abc"),
            "https://open-upload.tiktokapis.us/upload?upload_id=abc",
        )
        self.assertEqual(
            _validate_tiktok_upload_url("https://open-upload.tiktokapis.eu/upload?upload_id=xyz"),
            "https://open-upload.tiktokapis.eu/upload?upload_id=xyz",
        )
        with self.assertRaises(TikTokApiError):
            _validate_tiktok_upload_url("https://evil.example/upload")
        with self.assertRaises(TikTokApiError):
            _validate_tiktok_upload_url("http://open-upload.tiktokapis.us/upload")


if __name__ == "__main__":
    unittest.main()
