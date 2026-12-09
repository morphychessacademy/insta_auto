"""Tests for idempotent Meta Graph API publishing, Insights sync, and public URL checks."""

from __future__ import annotations

import sys
from pathlib import Path

import httpx

BACKEND_ROOT = Path(__file__).resolve().parent.parent / "backend"
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))

from app.services.instagram_client import InstagramPublishingService
from app.services.storage_service import JsonStorageService


def _seed_ready_post(tmp_path: Path, storage: JsonStorageService) -> str:
    img = tmp_path / "generated" / "posts" / "sample.jpg"
    img.parent.mkdir(parents=True, exist_ok=True)
    img.write_bytes(b"\xff\xd8\xff\xe0" + b"0" * 1024)
    storage.save_content_history(
        {
            "posts": [
                {
                    "post_uid": "testuid001",
                    "category": "whats_your_move",
                    "template_code": "T01",
                    "headline": "What's Your Move?",
                    "caption": "Test puzzle caption #MorphyChessAcademy #Chess #LearnChess #ChessPuzzle",
                    "image_repo_path": "generated/posts/sample.jpg",
                    "quality_report": {"passed": True, "score": 100},
                    "status": "ready_to_publish",
                    "ig_media_id": None,
                }
            ]
        }
    )
    return "testuid001"


def test_publish_skips_safely_when_credentials_missing(tmp_path: Path):
    storage = JsonStorageService(data_dir=tmp_path)
    uid = _seed_ready_post(tmp_path, storage)
    ig = InstagramPublishingService(storage=storage)
    ig.settings.ig_user_id = ""
    ig.settings.ig_access_token = ""

    res = ig.publish_post(uid)
    assert res["status"] == "skipped_no_credentials"
    assert res["ig_media_id"] is None


def test_publish_and_idempotent_duplicate_prevention(tmp_path: Path, monkeypatch):
    storage = JsonStorageService(data_dir=tmp_path)
    uid = _seed_ready_post(tmp_path, storage)

    ig = InstagramPublishingService(storage=storage)
    monkeypatch.setattr(ig.settings.__class__, "project_root", property(lambda _self: tmp_path))
    ig.settings.ig_user_id = "17841400000000001"
    ig.settings.ig_access_token = "test-token"
    ig.settings.github_repository = "morphy/insta_chess_automation"
    ig.settings.github_branch = "main"

    monkeypatch.setattr(JsonStorageService, "verify_public_url_reachable", staticmethod(lambda url, max_wait_seconds=45: (True, "HTTP 200 (image/jpeg)")))

    api_calls = []

    class FakeResponse:
        def __init__(self, code: int, payload: dict):
            self.status_code = code
            self._payload = payload
            self.text = str(payload)

        def json(self):
            return self._payload

    class FakeClient:
        def __init__(self, *args, **kwargs):
            pass

        def __enter__(self):
            return self

        def __exit__(self, *args):
            return False

        def post(self, url, data=None, **kwargs):
            api_calls.append(("POST", url))
            if url.endswith("/media"):
                return FakeResponse(200, {"id": "container_123"})
            if url.endswith("/media_publish"):
                return FakeResponse(200, {"id": "media_999"})
            return FakeResponse(404, {})

        def get(self, url, params=None, **kwargs):
            api_calls.append(("GET", url))
            if "container_123" in url:
                return FakeResponse(200, {"status_code": "FINISHED"})
            if "media_999" in url and "insights" in url:
                return FakeResponse(
                    200,
                    {
                        "data": [
                            {"name": "reach", "values": [{"value": 400}]},
                            {"name": "views", "values": [{"value": 520}]},
                            {"name": "likes", "values": [{"value": 42}]},
                            {"name": "comments", "values": [{"value": 8}]},
                            {"name": "shares", "values": [{"value": 5}]},
                            {"name": "saved", "values": [{"value": 15}]},
                        ]
                    },
                )
            if "media_999" in url:
                return FakeResponse(200, {"id": "media_999", "permalink": "https://www.instagram.com/p/TEST/"})
            return FakeResponse(404, {})

    monkeypatch.setattr(httpx, "Client", FakeClient)

    first = ig.publish_post(uid)
    assert first["status"] == "published"
    assert first["ig_media_id"] == "media_999"
    assert first["permalink"] == "https://www.instagram.com/p/TEST/"

    call_count_after_first = len(api_calls)
    # Second call MUST NOT hit Meta API again!
    second = ig.publish_post(uid)
    assert second["ig_media_id"] == "media_999"
    assert len(api_calls) == call_count_after_first

    # Analytics sync
    sync_res = ig.sync_analytics()
    assert sync_res["synced"] == 1
    analytics = storage.get_analytics_history()
    assert analytics["records"][0]["reach"] == 400
    assert analytics["records"][0]["views"] == 520
    assert analytics["records"][0]["engagement_rate"] == 17.5
