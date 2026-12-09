"""Chess legality verification and Stockfish tactical analysis service."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional

import chess
import chess.engine

from app.config import get_settings


@dataclass
class ChessValidationResult:
    """Structured verification output for puzzles, tips, and mistakes."""

    is_legal: bool
    fen: str
    side_to_move: str
    best_move_uci: Optional[str] = None
    best_move_san: Optional[str] = None
    pv_san: List[str] = field(default_factory=list)
    eval_cp: Optional[int] = None
    mate_in: Optional[int] = None
    expected_move_matches: Optional[bool] = None
    mistake_check: Optional[Dict[str, Any]] = None
    engine_name: str = "Stockfish"
    errors: List[str] = field(default_factory=list)


class ChessVerificationService:
    """Validates chess positions, puzzle solutions, and mistake comparisons with Stockfish."""

    def __init__(self, stockfish_path: Optional[str] = None) -> None:
        settings = get_settings()
        self.stockfish_path = stockfish_path or settings.resolve_stockfish_path()

    def is_engine_available(self) -> bool:
        return bool(self.stockfish_path)

    def _parse_board(self, fen: str) -> tuple[Optional[chess.Board], List[str]]:
        errors: List[str] = []
        try:
            board = chess.Board(fen.strip())
        except Exception as exc:
            return None, [f"Invalid FEN syntax: {exc}"]

        if not board.is_valid():
            errors.append(f"Illegal chess position (status flags={board.status()})")
        if board.is_game_over():
            errors.append("Position is already game over; no legal moves remain.")
        if len(board.pieces(chess.KING, chess.WHITE)) != 1 or len(board.pieces(chess.KING, chess.BLACK)) != 1:
            errors.append("Position must contain exactly one White King and one Black King.")
        return board, errors

    @staticmethod
    def _resolve_move(board: chess.Board, move_str: str) -> Optional[chess.Move]:
        raw = move_str.strip()
        try:
            mv = chess.Move.from_uci(raw.lower())
            if mv in board.legal_moves:
                return mv
        except Exception:
            pass
        try:
            mv = board.parse_san(raw)
            if mv in board.legal_moves:
                return mv
        except Exception:
            pass
        return None

    @staticmethod
    def _extract_score(score: chess.engine.PovScore, turn: chess.Color) -> tuple[Optional[int], Optional[int]]:
        pov = score.pov(turn)
        if pov.is_mate():
            return None, pov.mate()
        return pov.score(mate_score=10000), None

    def verify_position(
        self,
        fen: str,
        expected_best_move: Optional[str] = None,
        mistake_move: Optional[str] = None,
        depth: int = 14,
        require_engine: bool = True,
    ) -> ChessValidationResult:
        """Validate FEN legality and evaluate best move / mistake using Stockfish."""
        board, errors = self._parse_board(fen)
        if board is None:
            return ChessValidationResult(
                is_legal=False,
                fen=fen,
                side_to_move="Unknown",
                engine_name="python-chess",
                errors=errors,
            )

        side_to_move = "White" if board.turn == chess.WHITE else "Black"
        if errors:
            return ChessValidationResult(
                is_legal=False,
                fen=board.fen(),
                side_to_move=side_to_move,
                engine_name="python-chess",
                errors=errors,
            )

        if not self.stockfish_path:
            msg = "Stockfish binary not found; cannot verify puzzle solution."
            return ChessValidationResult(
                is_legal=not require_engine,
                fen=board.fen(),
                side_to_move=side_to_move,
                engine_name="python-chess (Stockfish missing)",
                errors=[msg] if require_engine else [],
            )

        engine: Optional[chess.engine.SimpleEngine] = None
        try:
            engine = chess.engine.SimpleEngine.popen_uci(self.stockfish_path)
            engine_name = engine.id.get("name", "Stockfish")
            info = engine.analyse(board, chess.engine.Limit(depth=depth, time=2.0), multipv=2)
            top = info[0] if isinstance(info, list) else info
            pv_moves: List[chess.Move] = top.get("pv", [])
            if not pv_moves:
                return ChessValidationResult(
                    is_legal=False,
                    fen=board.fen(),
                    side_to_move=side_to_move,
                    engine_name=engine_name,
                    errors=["Stockfish returned no principal variation move."],
                )

            best_move = pv_moves[0]
            best_uci = best_move.uci()
            best_san = board.san(best_move)

            pv_san: List[str] = []
            sim = board.copy()
            for mv in pv_moves[:6]:
                if mv in sim.legal_moves:
                    pv_san.append(sim.san(mv))
                    sim.push(mv)
                else:
                    break

            eval_cp, mate_in = self._extract_score(top["score"], board.turn)
            expected_matches: Optional[bool] = None

            if expected_best_move:
                parsed_expected = self._resolve_move(board, expected_best_move)
                if parsed_expected is None:
                    errors.append(f"Expected move '{expected_best_move}' is illegal in this position.")
                    expected_matches = False
                else:
                    # Also accept equivalent mate-in-1 moves or top engine multi-PV equivalents
                    if parsed_expected == best_move:
                        expected_matches = True
                    else:
                        # Check if expected move achieves the same forced mate (e.g. two mate-in-1 squares)
                        test_board = board.copy()
                        test_board.push(parsed_expected)
                        exp_info = engine.analyse(test_board, chess.engine.Limit(depth=max(8, depth - 2), time=1.0))
                        exp_score = exp_info["score"].pov(board.turn)
                        if test_board.is_checkmate() or (mate_in == 1 and test_board.is_checkmate()):
                            expected_matches = True
                            best_move = parsed_expected
                            best_uci = parsed_expected.uci()
                            best_san = board.san(parsed_expected)
                            pv_san = [best_san]
                        elif mate_in is not None and exp_score.is_mate() and exp_score.mate() == mate_in:
                            expected_matches = True
                        else:
                            expected_matches = False
                            errors.append(
                                f"Expected move '{board.san(parsed_expected)}' does not match Stockfish best move '{best_san}'."
                            )

            mistake_check: Optional[Dict[str, Any]] = None
            if mistake_move:
                parsed_mistake = self._resolve_move(board, mistake_move)
                if parsed_mistake is None:
                    errors.append(f"Mistake move '{mistake_move}' is illegal in the starting position.")
                    mistake_check = {"is_legal": False, "error": "Illegal mistake move"}
                else:
                    m_san = board.san(parsed_mistake)
                    m_board = board.copy()
                    m_board.push(parsed_mistake)
                    m_info = engine.analyse(m_board, chess.engine.Limit(depth=max(10, depth - 2), time=1.5))
                    m_eval_cp, m_mate_in = self._extract_score(m_info["score"], board.turn)
                    ref_pv = m_info.get("pv", [])
                    ref_san = m_board.san(ref_pv[0]) if ref_pv and ref_pv[0] in m_board.legal_moves else None
                    # Mistake must actually be worse than best move
                    best_numeric = (10000 - mate_in * 100) if mate_in and mate_in > 0 else (eval_cp or 0)
                    mistake_numeric = (
                        (-10000 - m_mate_in * 100) if m_mate_in and m_mate_in < 0
                        else ((10000 - m_mate_in * 100) if m_mate_in and m_mate_in > 0 else (m_eval_cp or 0))
                    )
                    swing_cp = best_numeric - mistake_numeric
                    is_worse = swing_cp >= 75
                    if not is_worse:
                        errors.append(
                            f"Mistake move '{m_san}' (eval {mistake_numeric}cp) is not clearly worse than best '{best_san}' ({best_numeric}cp)."
                        )
                    mistake_check = {
                        "is_legal": True,
                        "mistake_uci": parsed_mistake.uci(),
                        "mistake_san": m_san,
                        "after_mistake_fen": m_board.fen(),
                        "after_mistake_eval_cp": m_eval_cp,
                        "after_mistake_mate_in": m_mate_in,
                        "refutation_san": ref_san,
                        "cp_loss": swing_cp,
                        "confirmed_mistake": is_worse,
                    }

            return ChessValidationResult(
                is_legal=(len(errors) == 0),
                fen=board.fen(),
                side_to_move=side_to_move,
                best_move_uci=best_uci,
                best_move_san=best_san,
                pv_san=pv_san,
                eval_cp=eval_cp,
                mate_in=mate_in,
                expected_move_matches=expected_matches,
                mistake_check=mistake_check,
                engine_name=engine_name,
                errors=errors,
            )
        except Exception as exc:
            return ChessValidationResult(
                is_legal=False,
                fen=board.fen(),
                side_to_move=side_to_move,
                engine_name="Stockfish (error)",
                errors=[f"Stockfish verification failed: {exc}"],
            )
        finally:
            if engine is not None:
                try:
                    engine.quit()
                except Exception:
                    pass
