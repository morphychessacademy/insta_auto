"""CLI entrypoint: generate, verify with Stockfish, render 1080x1350 JPEG, run QA, and save JSON state."""

from __future__ import annotations

import argparse
import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

BACKEND_ROOT = Path(__file__).resolve().parent.parent
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))

from app.services.content_engine import ContentGenerationService
from app.services.storage_service import JsonStorageService


def _write_github_output(key: str, value: str) -> None:
    gh_out = os.environ.get("GITHUB_OUTPUT")
    if gh_out:
        with open(gh_out, "a", encoding="utf-8") as fh:
            fh.write(f"{key}={value}\n")


def main() -> int:
    parser = argparse.ArgumentParser(description="Generate one verified Morphy Chess Academy Instagram post.")
    parser.add_argument("--category", default="auto", help="Category or 'auto'")
    parser.add_argument("--difficulty", default=None, help="Easy | Medium | Hard (puzzles)")
    parser.add_argument("--topic-hint", default=None, help="Optional topic keyword hint")
    parser.add_argument("--custom-fen", default=None, help="Optional custom FEN")
    parser.add_argument(
        "--skip-if-generated-today",
        action="store_true",
        help="Skip generation if a post was already generated today in Asia/Kolkata.",
    )
    args = parser.parse_args()

    storage = JsonStorageService()
    if args.skip_if_generated_today:
        today_ist = datetime.now(timezone.utc).astimezone(ZoneInfo("Asia/Kolkata")).strftime("%Y-%m-%d")
        state = storage.get_publishing_state()
        if state.get("last_generated_date_ist") == today_ist and state.get("last_generated_post_uid"):
            existing_uid = state["last_generated_post_uid"]
            print(json.dumps({"skipped": True, "reason": "Already generated today (IST)", "post_uid": existing_uid}))
            _write_github_output("post_uid", existing_uid)
            _write_github_output("generated", "false")
            return 0

    service = ContentGenerationService(storage=storage)
    post = service.generate_post(
        category=args.category,
        difficulty=args.difficulty,
        topic_hint=args.topic_hint,
        custom_fen=args.custom_fen,
    )

    _write_github_output("post_uid", post["post_uid"])
    _write_github_output("generated", "true")
    _write_github_output("image_repo_path", post["image_repo_path"])
    _write_github_output("quality_passed", str(post["quality_report"]["passed"]).lower())

    print(
        json.dumps(
            {
                "post_uid": post["post_uid"],
                "category": post["category"],
                "template_code": post["template_code"],
                "headline": post["headline"],
                "image_repo_path": post["image_repo_path"],
                "quality_score": post["quality_report"]["score"],
                "quality_passed": post["quality_report"]["passed"],
                "quality_failures": post["quality_report"]["failures"],
                "generation_source": post["generation_source"],
            },
            indent=2,
            ensure_ascii=False,
        )
    )
    return 0 if post["quality_report"]["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
