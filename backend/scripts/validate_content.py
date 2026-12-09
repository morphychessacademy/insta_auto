"""CLI entrypoint: validate generated post quality, Stockfish chess accuracy, and JSON store integrity."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

BACKEND_ROOT = Path(__file__).resolve().parent.parent
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))

from app.config import get_settings
from app.services.chess_engine import ChessVerificationService
from app.services.quality_gate import CHESS_REQUIRED_CATEGORIES
from app.services.storage_service import JsonStorageService


def main() -> int:
    parser = argparse.ArgumentParser(description="Validate generated content and Stockfish chess legality.")
    parser.add_argument("--post-uid", default=None, help="Post UID to validate (defaults to latest)")
    parser.add_argument("--all", action="store_true", help="Validate all posts in content_history.json")
    args = parser.parse_args()

    settings = get_settings()
    storage = JsonStorageService()
    chess_svc = ChessVerificationService()

    history = storage.get_content_history()
    posts = history.get("posts", [])
    if not posts:
        print(json.dumps({"valid": True, "checked": 0, "note": "No generated posts yet."}))
        return 0

    targets = posts if args.all else (
        [p for p in posts if p["post_uid"] == args.post_uid] if args.post_uid else [posts[0]]
    )
    if not targets:
        print(json.dumps({"valid": False, "error": f"Post UID '{args.post_uid}' not found."}))
        return 1

    failures = []
    for p in targets:
        uid = p["post_uid"]
        img_path = settings.project_root / p["image_repo_path"]
        if not img_path.exists():
            failures.append(f"{uid}: Missing rendered image {p['image_repo_path']}")
        if not p.get("quality_report", {}).get("passed"):
            failures.append(f"{uid}: Quality report did not pass ({p.get('quality_report', {}).get('failures')})")

        cv = p.get("chess_verification")
        if cv and p["category"] in CHESS_REQUIRED_CATEGORIES:
            expected_mv = cv.get("best_move_san") if p["category"] in {"whats_your_move", "chess_mistakes", "tactical_puzzle", "chess_challenge"} else None
            res = chess_svc.verify_position(
                fen=cv["fen"],
                expected_best_move=expected_mv,
                mistake_move=cv.get("mistake_move_san"),
                depth=12,
                require_engine=True,
            )
            if not res.is_legal:
                failures.append(f"{uid}: Stockfish re-validation failed: {res.errors}")

    result = {
        "valid": len(failures) == 0,
        "checked": len(targets),
        "stockfish_available": chess_svc.is_engine_available(),
        "failures": failures,
    }
    print(json.dumps(result, indent=2))
    return 0 if not failures else 1


if __name__ == "__main__":
    raise SystemExit(main())
