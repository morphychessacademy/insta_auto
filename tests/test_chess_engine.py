"""Tests for python-chess + Stockfish legality, puzzle verification, and mistake refutation across all banks."""

from __future__ import annotations

import sys
from pathlib import Path

BACKEND_ROOT = Path(__file__).resolve().parent.parent / "backend"
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))

from app.services.chess_engine import ChessVerificationService
from app.services.content_engine import (
    VERIFIED_CHALLENGES,
    VERIFIED_ENDGAMES,
    VERIFIED_LEARNING,
    VERIFIED_MISTAKES,
    VERIFIED_OPENINGS,
    VERIFIED_PUZZLES,
    VERIFIED_TACTICAL_PUZZLES,
    VERIFIED_VOCABULARY,
)


def test_stockfish_is_available():
    svc = ChessVerificationService()
    assert svc.is_engine_available(), "Stockfish binary must be resolvable for chess verification"


def test_verify_valid_mate_in_one():
    svc = ChessVerificationService()
    res = svc.verify_position(
        fen="6k1/5ppp/8/8/8/7P/5PPK/4Q3 w - - 0 1",
        expected_best_move="Qe8#",
        depth=12,
    )
    assert res.is_legal is True
    assert res.side_to_move == "White"
    assert res.best_move_san == "Qe8#"
    assert res.mate_in == 1
    assert res.expected_move_matches is True
    assert res.errors == []


def test_all_curated_chess_banks_pass_stockfish():
    svc = ChessVerificationService()

    for p in VERIFIED_PUZZLES + VERIFIED_TACTICAL_PUZZLES + VERIFIED_CHALLENGES:
        res = svc.verify_position(fen=p["fen"], expected_best_move=p["expected_best"], depth=12)
        assert res.is_legal is True, f"Puzzle {p['topic_key']} failed: {res.errors}"

    for m in VERIFIED_MISTAKES:
        res = svc.verify_position(
            fen=m["fen"], expected_best_move=m["better_move"], mistake_move=m["mistake_move"], depth=12
        )
        assert res.is_legal is True, f"Mistake {m['topic_key']} failed: {res.errors}"
        assert res.mistake_check and res.mistake_check["confirmed_mistake"] is True

    for item in VERIFIED_VOCABULARY + VERIFIED_ENDGAMES:
        res = svc.verify_position(fen=item["fen"], expected_best_move=item.get("expected_best"), depth=12)
        assert res.is_legal is True, f"Concept {item['topic_key']} failed: {res.errors}"

    for item in VERIFIED_LEARNING + VERIFIED_OPENINGS:
        res = svc.verify_position(fen=item["fen"], depth=12)
        assert res.is_legal is True, f"Lesson/Opening {item['topic_key']} failed: {res.errors}"


def test_verify_black_to_move_mate():
    svc = ChessVerificationService()
    res = svc.verify_position(
        fen="4r1k1/5ppp/8/8/8/8/5PPP/6K1 b - - 0 1",
        expected_best_move="Re1#",
        depth=12,
    )
    assert res.is_legal is True
    assert res.side_to_move == "Black"
    assert res.best_move_san == "Re1#"
    assert res.mate_in == 1


def test_reject_illegal_fen_and_wrong_solution():
    svc = ChessVerificationService()
    bad = svc.verify_position(fen="4k3/8/8/8/8/8/4K3/4K3 w - - 0 1")
    assert bad.is_legal is False
    assert bad.errors

    wrong = svc.verify_position(
        fen="6k1/5ppp/8/8/8/7P/5PPK/4Q3 w - - 0 1",
        expected_best_move="h4",
        depth=12,
    )
    assert wrong.is_legal is False
    assert wrong.expected_move_matches is False
