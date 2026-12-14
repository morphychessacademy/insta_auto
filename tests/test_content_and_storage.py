"""Tests for JSON persistence, verified curriculum generation, deduplication, and T07 safety."""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

BACKEND_ROOT = Path(__file__).resolve().parent.parent / "backend"
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))

from app.services.content_engine import ContentGenerationService
from app.services.storage_service import JsonStorageService


def test_json_storage_initializes_all_files(tmp_path: Path):
    storage = JsonStorageService(data_dir=tmp_path)
    for fname in (
        "settings.json",
        "content_history.json",
        "post_history.json",
        "publishing_state.json",
        "analytics_history.json",
        "logs.json",
    ):
        assert (tmp_path / fname).exists()


def test_student_achievements_blocks_fabrication(tmp_path: Path):
    storage = JsonStorageService(data_dir=tmp_path)
    svc = ContentGenerationService(storage=storage)
    with pytest.raises(ValueError, match="Fabricating student achievements is blocked"):
        svc.generate_post(category="student_achievements")


def test_generate_puzzle_and_prevent_duplicate_topics(tmp_path: Path, monkeypatch):
    storage = JsonStorageService(data_dir=tmp_path)
    svc = ContentGenerationService(storage=storage)
    svc.settings.gemini_api_key = ""  # keep unit tests offline and deterministic
    # Redirect generated/posts output into tmp_path via settings monkeypatch
    monkeypatch.setattr(svc.settings.__class__, "project_root", property(lambda _self: tmp_path))
    # Keep real assets dir & logo path while writing generated/ into tmp_path
    real_root = Path(__file__).resolve().parent.parent
    monkeypatch.setattr(svc.renderer, "templates_dir", real_root / "assets" / "templates")
    monkeypatch.setattr(svc.settings.__class__, "assets_dir", property(lambda _self: real_root / "assets"))
    monkeypatch.setattr(svc.settings.__class__, "logo_file_path", property(lambda _self: real_root / "assets" / "brand" / "logo.png"))

    p1 = svc.generate_post(category="whats_your_move")
    p2 = svc.generate_post(category="whats_your_move")

    assert p1["quality_report"]["passed"] is True
    assert p2["quality_report"]["passed"] is True
    assert p1["topic_key"] != p2["topic_key"]
    assert p1["caption_hash"] != p2["caption_hash"]
    assert (tmp_path / p1["image_repo_path"]).exists()


def test_tactical_puzzle_prefers_unused_and_allows_reuse_after_cooldown(tmp_path: Path, monkeypatch):
    from datetime import datetime, timedelta, timezone

    storage = JsonStorageService(data_dir=tmp_path)
    svc = ContentGenerationService(storage=storage)
    svc.settings.gemini_api_key = ""
    monkeypatch.setattr(svc.settings.__class__, "project_root", property(lambda _self: tmp_path))
    real_root = Path(__file__).resolve().parent.parent
    monkeypatch.setattr(svc.renderer, "templates_dir", real_root / "assets" / "templates")
    monkeypatch.setattr(svc.settings.__class__, "assets_dir", property(lambda _self: real_root / "assets"))
    monkeypatch.setattr(svc.settings.__class__, "logo_file_path", property(lambda _self: real_root / "assets" / "brand" / "logo.png"))

    # Generate all 3 tactical puzzles, then age them past the 7-day cooldown
    p1 = svc.generate_post(category="tactical_puzzle")
    p2 = svc.generate_post(category="tactical_puzzle")
    p3 = svc.generate_post(category="tactical_puzzle")
    assert len({p1["topic_key"], p2["topic_key"], p3["topic_key"]}) == 3
    assert all(p["quality_report"]["passed"] for p in (p1, p2, p3))

    old_ts = (datetime.now(timezone.utc) - timedelta(days=10)).isoformat()
    history = storage.get_content_history()
    for p in history["posts"]:
        p["created_at_utc"] = old_ts
    storage.save_content_history(history)

    # Reusing a topic after cooldown should pass QA (no_duplicate_content = True)
    p4 = svc.generate_post(category="tactical_puzzle")
    assert p4["quality_report"]["passed"] is True
    assert p4["quality_report"]["checks"]["no_duplicate_content"]["passed"] is True
