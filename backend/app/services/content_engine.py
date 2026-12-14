"""JSON-backed Verified Chess Curriculum & Gemini Free-Tier Content Engine (15 Templates)."""

from __future__ import annotations

import hashlib
import json
import random
import uuid
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, List, Optional, Tuple
from zoneinfo import ZoneInfo

import chess

from app.config import get_settings
from app.services.caption_engine import CaptionService
from app.services.chess_engine import ChessValidationResult, ChessVerificationService
from app.services.image_renderer import TemplateImageRenderer
from app.services.quality_gate import CATEGORY_TEMPLATE_MAP, QualityGateService
from app.services.storage_service import JsonStorageService

# ==============================================================================
# VERIFIED CHESS CONTENT BANKS (ALL CHESS POSITIONS VALIDATED BY STOCKFISH 19)
# ==============================================================================

VERIFIED_PUZZLES: List[Dict[str, Any]] = [
    {
        "topic_key": "puzzle_queen_mate_e8",
        "difficulty": "Easy",
        "theme": "Checkmate in 1",
        "fen": "6k1/5ppp/8/8/8/7P/5PPK/4Q3 w - - 0 1",
        "expected_best": "Qe8#",
        "hook_prefix": "Can you spot the",
        "hook_highlight": "winning checkmate?",
        "explanation": "White plays Qe8#! The Black King on g8 is trapped behind its own pawns on f7, g7, and h7.",
    },
    {
        "topic_key": "puzzle_knight_captures_queen",
        "difficulty": "Medium",
        "theme": "Tactical Capture",
        "fen": "4k3/8/8/3q4/8/2N5/8/4K3 w - - 0 1",
        "expected_best": "Nxd5",
        "hook_prefix": "Can you find the",
        "hook_highlight": "best move for White?",
        "explanation": "White wins the Black Queen immediately with Nxd5! Always check for undefended pieces.",
    },
    {
        "topic_key": "puzzle_royal_knight_fork_c7",
        "difficulty": "Medium",
        "theme": "Knight Fork",
        "fen": "r3k3/8/8/3N4/8/8/4PPP1/4K3 w q - 0 1",
        "expected_best": "Nc7+",
        "hook_prefix": "Can you find the",
        "hook_highlight": "Knight fork?",
        "explanation": "White plays Nc7+! This double attack checks the Black King on e8 and attacks the Rook on a8.",
    },
    {
        "topic_key": "puzzle_back_rank_rook_mate",
        "difficulty": "Easy",
        "theme": "Back Rank Mate",
        "fen": "6k1/5ppp/8/8/8/8/5PPP/3R2K1 w - - 0 1",
        "expected_best": "Rd8#",
        "hook_prefix": "Can you find the",
        "hook_highlight": "back-rank mate?",
        "explanation": "Rd8# delivers an instant back-rank checkmate! Black's pawns block the King from escaping forward.",
    },
    {
        "topic_key": "puzzle_black_back_rank_mate",
        "difficulty": "Easy",
        "theme": "Back Rank Mate",
        "fen": "4r1k1/5ppp/8/8/8/8/5PPP/6K1 b - - 0 1",
        "expected_best": "Re1#",
        "hook_prefix": "Black to move — spot",
        "hook_highlight": "the checkmate!",
        "explanation": "Re1# is checkmate! Black's Rook controls the entire 1st rank while White's pawns block the King.",
    },
    {
        "topic_key": "puzzle_pawn_promotion",
        "difficulty": "Hard",
        "theme": "Endgame Promotion",
        "fen": "8/4P1k1/8/6K1/8/8/8/8 w - - 0 1",
        "expected_best": "e8=Q",
        "hook_prefix": "Can you convert this",
        "hook_highlight": "winning endgame?",
        "explanation": "White promotes the passed pawn with e8=Q! Promoting into a Queen secures an immediate win.",
    },
]

VERIFIED_QUOTES: List[Dict[str, Any]] = [
    {
        "topic_key": "quote_capablanca_losses",
        "quote_before": "You may learn much more from a game you lose than from",
        "quote_highlight": "a game you win.",
        "quote_after": "",
        "attribution": "José Raúl Capablanca",
        "visual_path": "assets/media_library/studio_black_king.png",
        "quote_reflection": "Every mistake on the chessboard becomes a stepping stone toward sharper calculation and calm resilience.",
    },
    {
        "topic_key": "quote_lasker_better_move",
        "quote_before": "When you see a good move,",
        "quote_highlight": "look for a better one.",
        "quote_after": "",
        "attribution": "Emanuel Lasker",
        "visual_path": "assets/media_library/studio_white_knight.png",
        "quote_reflection": "Pausing for 10 extra seconds teaches young players patience, calculation, and impulse control.",
    },
    {
        "topic_key": "quote_chernev_beginner",
        "quote_before": "Every chess master was once",
        "quote_highlight": "a beginner.",
        "quote_after": "",
        "attribution": "Irving Chernev",
        "visual_path": "assets/media_library/studio_black_king.png",
        "quote_reflection": "Confidence grows one lesson at a time. Structured coaching helps every child progress with joy.",
    },
    {
        "topic_key": "quote_pascal_gymnasium",
        "quote_before": "Chess is the",
        "quote_highlight": "gymnasium of the mind.",
        "quote_after": "",
        "attribution": "Blaise Pascal",
        "visual_path": "assets/media_library/studio_white_knight.png",
        "quote_reflection": "Regular chess practice exercises focus, memory, and logical planning in a fun, screen-smart format.",
    },
]

VERIFIED_TIPS: List[Dict[str, Any]] = [
    {
        "topic_key": "tip_control_centre",
        "title_prefix": "Control the",
        "title_highlight": "Centre!",
        "subtitle": "A strong centre (d4, d5, e4, e5) helps you develop pieces, control the board and create plans.",
        "quick_tips": [
            "Try to <strong>occupy d4 and e4</strong> (or d5 and e5).",
            "Use your pieces to <strong>support</strong> the centre.",
            "Avoid <strong>moving</strong> the same piece too many times.",
        ],
        "coach_rule": "Control the 4 central squares to gain maximum space!",
        "takeaway_prefix": "A strong centre leads to a",
        "takeaway_highlight": "stronger game!",
        "visual_path": "assets/media_library/child_tip_girl_cutout.png",
        "fen": "rnbqkbnr/pppp1ppp/8/4p3/4P3/5N2/PPPP1PPP/RNBQKB1R b KQkq - 1 2",
    },
    {
        "topic_key": "tip_develop_knights_bishops",
        "title_prefix": "Develop Your",
        "title_highlight": "Pieces!",
        "subtitle": "Bring Knights and Bishops out toward the centre early so your whole team can join the game.",
        "quick_tips": [
            "Bring out <strong>Knights before Bishops</strong> in most openings.",
            "Develop each minor piece <strong>once</strong> to an active square.",
            "Keep your <strong>Queen safe</strong> until minor pieces are active.",
        ],
        "coach_rule": "Chess is a team game — bring every piece into action!",
        "takeaway_prefix": "Active pieces create",
        "takeaway_highlight": "winning chances!",
        "visual_path": "assets/media_library/child_tip_girl_cutout.png",
        "fen": "r1bqkbnr/pppp1ppp/2n5/4p3/2B1P3/5N2/PPPP1PPP/RNBQK2R b KQkq - 3 3",
    },
    {
        "topic_key": "tip_king_safety_castle",
        "title_prefix": "Castle Early for",
        "title_highlight": "King Safety!",
        "subtitle": "Castling tucks your King behind protective pawns while bringing your Rook straight into play.",
        "quick_tips": [
            "Aim to <strong>castle within the first 7–10 moves</strong>.",
            "Keep the <strong>three pawns</strong> in front of your castled King intact.",
            "Notice how castling connects your <strong>Rooks</strong> automatically.",
        ],
        "coach_rule": "Never leave your King stranded in an open centre!",
        "takeaway_prefix": "A safe King lets you",
        "takeaway_highlight": "attack with confidence!",
        "visual_path": "assets/media_library/child_tip_girl_cutout.png",
        "fen": "r1bqk2r/pppp1ppp/2n2n2/2b1p3/2B1P3/3P1N2/PPP2PPP/RNBQ1RK1 b kq - 0 5",
    },
]

VERIFIED_FACTS: List[Dict[str, Any]] = [
    {
        "topic_key": "fact_chaturanga_origin",
        "title_prefix": "Chess Began in",
        "title_highlight": "Ancient India!",
        "fact_topic": "Chess History",
        "fact_body": "Chess evolved from an ancient Indian strategy game called Chaturanga around the 6th century CE — meaning 'four divisions' of the army.",
        "key_points": [
            "Infantry became today's Pawns.",
            "Cavalry became the leaping Knights.",
            "Chariots evolved into Rooks, and Elephants became Bishops.",
        ],
        "takeaway_prefix": "Every game connects us to",
        "takeaway_highlight": "1,400+ years of strategy!",
        "visual_path": "assets/media_library/studio_white_knight.png",
    },
    {
        "topic_key": "fact_checkmate_persian",
        "title_prefix": "What Does",
        "title_highlight": "Checkmate Mean?",
        "fact_topic": "Terminology",
        "fact_body": "The word 'Checkmate' comes from the Persian phrase 'Shah Mat', which translates to 'the King is helpless' or 'ambushed.'",
        "key_points": [
            "A King is never captured in chess — it is checkmated.",
            "Checkmate means the King is in check with zero legal escapes.",
            "If the King is NOT in check and has no legal moves, it's a Stalemate draw!",
        ],
        "takeaway_prefix": "Knowing the rules saves",
        "takeaway_highlight": "tricky endgames!",
        "visual_path": "assets/media_library/studio_black_king.png",
    },
    {
        "topic_key": "fact_paul_morphy_opera",
        "title_prefix": "Who Was",
        "title_highlight": "Paul Morphy?",
        "fact_topic": "Chess Legends",
        "fact_body": "Our academy is named after Paul Morphy (1837–1884), the brilliant American chess prodigy famous for rapid piece development and open attacks.",
        "key_points": [
            "Played his legendary 'Opera Game' in Paris in 1858.",
            "Showed why developing every piece fast beats chasing pawns.",
            "His timeless games remain essential lessons for young learners today.",
        ],
        "takeaway_prefix": "Morphy proved teamwork beats",
        "takeaway_highlight": "greedy material grabs!",
        "visual_path": "assets/media_library/studio_white_knight.png",
        "fen": "4kb1r/p2n1ppp/4q3/4p1B1/4P3/1Q6/PPP2PPP/2KR4 w k - 0 15",
    },
]

VERIFIED_LEARNING: List[Dict[str, Any]] = [
    {
        "topic_key": "lesson_cct_thinking_process",
        "title_prefix": "The 3-Step",
        "title_highlight": "Thinking Check!",
        "subtitle": "Teach young players to scan every move systematically before touching a piece.",
        "fen": "r1bqkb1r/pppp1ppp/2n2n2/4p3/2B1P3/5N2/PPPP1PPP/RNBQK2R w KQkq - 4 4",
        "arrow_uci": "f3g5",
        "highlight_squares": ["f7", "g5", "c4"],
        "board_caption": "White eyes f7 with Bc4 & Ng5 — always scan threats!",
        "steps": [
            {"title": "Check for Checks", "desc": "Can you put the opponent's King in check safely or force a weakness?"},
            {"title": "Check for Captures", "desc": "Is any opponent piece unprotected or poorly defended right now?"},
            {"title": "Check Opponent Threats", "desc": "Ask: 'What does my opponent want to play next move?' before moving."},
        ],
        "takeaway_prefix": "Checks, Captures & Threats stop",
        "takeaway_highlight": "90% of beginner blunders!",
    },
    {
        "topic_key": "lesson_pawn_structure_basics",
        "title_prefix": "Smart Pawn",
        "title_highlight": "Structure Basics!",
        "subtitle": "Pawns can never move backward — make every pawn push count!",
        "fen": "rnbqkbnr/ppp2ppp/4p3/3p4/3PP3/8/PPP2PPP/RNBQKBNR w KQkq - 0 3",
        "arrow_uci": "e4d5",
        "highlight_squares": ["d4", "e4", "d5"],
        "board_caption": "Central pawns on d4 & e4 lock down space for your pieces.",
        "steps": [
            {"title": "Support Neighbours", "desc": "Keep pawns side by side or protecting each other in clean chains."},
            {"title": "Avoid Doubled Pawns", "desc": "Try not to stack two pawns on the same file without a clear reason."},
            {"title": "Protect King Pawns", "desc": "Wait before pushing the three pawns shielding your castled King!"},
        ],
        "takeaway_prefix": "Healthy pawns build a",
        "takeaway_highlight": "rock-solid position!",
    },
]

VERIFIED_MISTAKES: List[Dict[str, Any]] = [
    {
        "topic_key": "mistake_scholars_mate_blunder",
        "subtitle": "Don't chase White's Queen carelessly before guarding the weak f7 square!",
        "fen": "r1bqkbnr/pppp1ppp/2n5/4p2Q/2B1P3/8/PPPP1PPP/RNB1K1NR b KQkq - 3 3",
        "mistake_move": "Nf6",
        "better_move": "g6",
        "mistake_note": "Blocking with Nf6 ignores the threat on f7 and allows Qxf7# checkmate!",
        "best_note": "Playing g6 blocks the Queen's attack on f7 and pushes the Queen back safely.",
        "takeaway_prefix": "Always check what your opponent's",
        "takeaway_highlight": "last move threatens!",
    },
    {
        "topic_key": "mistake_fools_mate_f_pawn",
        "subtitle": "Pushing the f-pawn too early exposes your King's diagonal!",
        "fen": "rnbqkbnr/pppp1ppp/8/4p3/6P1/8/PPPPPP1P/RNBQKBNR w KQkq - 0 2",
        "mistake_move": "f3",
        "better_move": "d4",
        "mistake_note": "Playing f3 after g4 opens the e1–h4 diagonal and walks straight into Qh4# checkmate!",
        "best_note": "Playing d4 challenges the centre immediately while keeping your King safely shielded.",
        "takeaway_prefix": "Protect your King's diagonal",
        "takeaway_highlight": "in the opening!",
    },
    {
        "topic_key": "mistake_hanging_knight_fork",
        "subtitle": "Check for Knight forks before pushing a quiet pawn!",
        "fen": "r3k3/7p/8/3N4/8/8/4PPP1/4K3 b q - 0 1",
        "mistake_move": "h6",
        "better_move": "Ra1+",
        "mistake_note": "Playing h6 allows Nc7+! White forks your King and Rook on the next move.",
        "best_note": "Playing Ra1+ activates your Rook with check and immediately escapes the fork!",
        "takeaway_prefix": "Watch out for Knights",
        "takeaway_highlight": "near your King!",
    },
]

VERIFIED_OPENINGS: List[Dict[str, Any]] = [
    {
        "topic_key": "opening_italian_game",
        "title_prefix": "Master the",
        "title_highlight": "Italian Game!",
        "opening_moves": "1. e4 e5  2. Nf3 Nc6  3. Bc4",
        "fen": "r1bqkbnr/pppp1ppp/2n5/4p3/2B1P3/5N2/PPPP1PPP/RNBQK2R b KQkq - 3 3",
        "arrow_uci": "f1c4",
        "highlight_squares": ["e4", "e5", "f7", "c4"],
        "main_goal": "Claim the centre with e4, develop your Knight toward f3, and aim your Bishop straight at Black's vulnerable f7 pawn while preparing to castle quickly.",
        "watch_out": "Never neglect your own King safety — castle early and avoid pushing flank pawns before your minor pieces are developed!",
        "principles": [
            {"label": "01 • Centre", "desc": "Control e4 & d4 early"},
            {"label": "02 • Speed", "desc": "Develop Knights & Bishops"},
            {"label": "03 • Safety", "desc": "Castle within 6 moves"},
        ],
    },
    {
        "topic_key": "opening_london_setup",
        "title_prefix": "Solid",
        "title_highlight": "Queen's Pawn Setup!",
        "opening_moves": "1. d4 d5  2. Nf3 Nf6  3. Bf4",
        "fen": "rnbqkb1r/ppp1pppp/5n2/3p4/3P1B2/5N2/PPP1PPPP/RN1QKB1R b KQkq - 3 3",
        "arrow_uci": "c1f4",
        "highlight_squares": ["d4", "d5", "e5", "f4"],
        "main_goal": "Develop the dark-squared Bishop to f4 BEFORE playing e3 so it never gets trapped behind your own pawns, forming a sturdy pyramid on c3–d4–e3.",
        "watch_out": "Keep an eye on c2 if Black plays Qb6 — defend calmly with c3 or Qc1!",
        "principles": [
            {"label": "01 • Pyramid", "desc": "Build sturdy c3-d4-e3 pawns"},
            {"label": "02 • Active Bishop", "desc": "Bring Bf4 outside pawn chain"},
            {"label": "03 • Teamwork", "desc": "Coordinate e5 & c4 breaks"},
        ],
    },
]

VERIFIED_TACTICAL_PUZZLES: List[Dict[str, Any]] = [
    {
        "topic_key": "tactic_windmill_pin_bishop",
        "theme": "Pin & Win",
        "headline": "Win Material Using a Pin!",
        "difficulty": "Medium",
        "fen": "4k3/8/4q3/8/8/1B6/8/4K3 w - - 0 1",
        "expected_best": "Bxe6",
        "puzzle_question": "Notice the Bishop on the a2–g8 diagonal! What is White's cleanest win?",
        "explanation": "Bxe6 wins the Queen right away — the Black King behind it cannot prevent the capture!",
    },
    {
        "topic_key": "tactic_double_attack_fork",
        "theme": "Double Attack",
        "headline": "Spot the Knight Fork!",
        "difficulty": "Medium",
        "fen": "r3k3/8/8/3N4/8/8/4PPP1/4K3 w q - 0 1",
        "expected_best": "Nc7+",
        "puzzle_question": "Where can the White Knight jump to attack two valuable targets at once?",
        "explanation": "Nc7+ forks the Black King on e8 and the Rook on a8, winning the Rook cleanly!",
    },
    {
        "topic_key": "tactic_back_rank_smother",
        "theme": "Checkmate",
        "headline": "Strike on the Back Rank!",
        "difficulty": "Easy",
        "fen": "6k1/5ppp/8/8/8/8/5PPP/3R2K1 w - - 0 1",
        "expected_best": "Rd8#",
        "puzzle_question": "Black's King has no escape squares forward. Deliver the finishing blow!",
        "explanation": "Rd8# is instant checkmate because Black's f7, g7, and h7 pawns block any escape.",
    },
]

VERIFIED_MYTH_VS_FACT: List[Dict[str, Any]] = [
    {
        "topic_key": "myth_genius_only",
        "myth_statement": "Chess is only for math prodigies or genius kids.",
        "myth_reason": "Many beginners feel intimidated by grandmaster games and assume you need a special gift before starting.",
        "fact_statement": "Chess is a learnable skill anyone aged 5+ can enjoy.",
        "fact_reason": "With structured step-by-step coaching, every child can master patterns, tactics, and strategic thinking at their own pace.",
        "fact_badge": "Built Through Practice & Guidance",
        "takeaway_prefix": "Every grandmaster began with",
        "takeaway_highlight": "learning how pieces move!",
    },
    {
        "topic_key": "myth_early_queen",
        "myth_statement": "Bring your Queen out on Move 2 to attack fast.",
        "myth_reason": "The Queen is the strongest piece on the board, so new players often try to checkmate immediately with her.",
        "fact_statement": "Developing Knights and Bishops first is stronger.",
        "fact_reason": "When the Queen comes out too early, your opponent develops minor pieces while chasing her around, gaining huge time and centre control.",
        "fact_badge": "Core Opening Principle",
        "takeaway_prefix": "Develop your whole team before",
        "takeaway_highlight": "launching a Queen attack!",
    },
]

VERIFIED_VOCABULARY: List[Dict[str, Any]] = [
    {
        "topic_key": "vocab_knight_fork",
        "term": "Fork",
        "part_of_speech": "Tactical Motif",
        "definition": "A single move by one piece (most famously a Knight!) that attacks two or more enemy pieces at the exact same time.",
        "fen": "r3k3/8/8/3N4/8/8/4PPP1/4K3 w q - 0 1",
        "expected_best": "Nc7+",
        "arrow_uci": "d5c7",
        "highlight_squares": ["e8", "a8", "c7"],
        "example_label": "Example: Nc7+ forks King (e8) & Rook (a8)",
        "spot_tips": [
            "Look for enemy King and Queen/Rook standing on the same square color.",
            "Knights jump in 'L' shapes — always scan squares two steps away!",
            "A fork with CHECK is extra strong because the King must respond first.",
        ],
        "takeaway_prefix": "Master forks to turn one move into",
        "takeaway_highlight": "a winning double attack!",
    },
    {
        "topic_key": "vocab_checkmate",
        "term": "Checkmate",
        "part_of_speech": "Game-Ending Rule",
        "definition": "When the King is under direct attack (in check) and has zero legal moves to escape, block, or capture the attacker.",
        "fen": "6k1/5ppp/8/8/8/8/5PPP/3R2K1 w - - 0 1",
        "expected_best": "Rd8#",
        "arrow_uci": "d1d8",
        "highlight_squares": ["g8", "d8"],
        "example_label": "Example: Rd8# traps Black's King on g8",
        "spot_tips": [
            "Check 1: Is the enemy King currently under attack?",
            "Check 2: Can any enemy piece capture the attacker or block the check?",
            "Check 3: Can the King step safely to a square NOT attacked by your pieces?",
        ],
        "takeaway_prefix": "Remember: Checkmate ends the game",
        "takeaway_highlight": "on the spot!",
    },
]

VERIFIED_ENDGAMES: List[Dict[str, Any]] = [
    {
        "topic_key": "endgame_pawn_promotion_push",
        "concept_tag": "Passed Pawn",
        "title_prefix": "Promote Your",
        "title_highlight": "Passed Pawn!",
        "fen": "8/4P1k1/8/6K1/8/8/8/8 w - - 0 1",
        "expected_best": "e8=Q",
        "arrow_uci": "e7e8",
        "highlight_squares": ["e8", "e7"],
        "position_caption": "White plays e8=Q to create a decisive Queen!",
        "golden_rule": "A passed pawn has NO enemy pawns in front of it or on adjacent files — push it with King support!",
        "plan_steps": [
            "Keep your King active in front of or alongside your pawn.",
            "Use King opposition to shoulder away the defending King.",
            "Promote on the 8th rank to a Queen (watch out for Stalemate!).",
        ],
        "takeaway_prefix": "Endgames turn",
        "takeaway_highlight": "small edges into victories!",
    },
    {
        "topic_key": "endgame_back_rank_rook",
        "concept_tag": "Rook Endgame",
        "title_prefix": "Activate Your",
        "title_highlight": "Rook in Endgames!",
        "fen": "6k1/5ppp/8/8/8/7P/5PPK/3R4 w - - 0 1",
        "expected_best": "Rd8#",
        "arrow_uci": "d1d8",
        "highlight_squares": ["d8", "g8"],
        "position_caption": "Active Rooks control open files & back ranks!",
        "golden_rule": "Rooks belong behind passed pawns and on open files — passive Rooks lose endgames.",
        "plan_steps": [
            "Place Rooks on open files with zero pawns blocking them.",
            "Create 'luft' (like h3) so your own King never gets back-rank mated.",
            "Invade the 7th or 8th rank to attack enemy pawns and King.",
        ],
        "takeaway_prefix": "An active Rook is worth",
        "takeaway_highlight": "an extra pawn in endgames!",
    },
]

VERIFIED_PARENT_EDUCATION: List[Dict[str, Any]] = [
    {
        "topic_key": "parent_four_life_skills",
        "title_prefix": "Why Chess Helps",
        "title_highlight": "Kids Thrive!",
        "subtitle": "More than a board game — guided chess lessons practice real-life thinking habits in a fun, screen-smart setting.",
        "photo_caption": "Live 1:6 Interactive Chess Classes • Ages 5–15",
        "visual_path": "assets/media_library/child_chess_tip_2.png",
        "skills": [
            {"title": "Laser Focus", "desc": "Trains sustained attention span and board visualization without distractions."},
            {"title": "Step-by-Step Planning", "desc": "Encourages kids to think 2–3 moves ahead before taking action."},
            {"title": "Patience & Calm", "desc": "Helps young learners pause, slow down impulses, and stay composed."},
            {"title": "Resilience & Learning", "desc": "Teaches children to review mistakes constructively and try smarter solutions."},
        ],
    },
    {
        "topic_key": "parent_screen_time_smart",
        "title_prefix": "Turn Screen Time Into",
        "title_highlight": "Brain Time!",
        "subtitle": "Our moderated 45-minute live Zoom classes keep young minds active, engaged, and mentored in real time.",
        "photo_caption": "FIDE Certified Coaches • Zero Pre-Recorded Videos",
        "visual_path": "assets/media_library/academy_promo_hero.png",
        "skills": [
            {"title": "Active Coaching", "desc": "Two-way interaction with live board feedback at every step."},
            {"title": "Small 1:6 Batches", "desc": "Every student participates actively and gets personal guidance."},
            {"title": "Decision-Making", "desc": "Comparing candidate moves builds logical confidence off the board too."},
            {"title": "Healthy Sportsmanship", "desc": "Friendly club matches build grace in both wins and losses."},
        ],
    },
]

VERIFIED_CHALLENGES: List[Dict[str, Any]] = [
    {
        "topic_key": "challenge_mate_in_one_queen",
        "challenge_type": "Mate in 1 Challenge",
        "title_prefix": "Can You Spot the",
        "title_highlight": "Winning Move?",
        "fen": "6k1/5ppp/8/8/8/7P/5PPK/4Q3 w - - 0 1",
        "expected_best": "Qe8#",
        "decoys": ["Qe5", "Kg3"],
        "explanation": "Qe8# is checkmate in one! Qe5 and Kg3 miss the immediate back-rank mate.",
    },
    {
        "topic_key": "challenge_black_rook_mate",
        "challenge_type": "Tactical Challenge",
        "title_prefix": "Black to Play —",
        "title_highlight": "Find the Mate!",
        "fen": "4r1k1/5ppp/8/8/8/8/5PPP/6K1 b - - 0 1",
        "expected_best": "Re1#",
        "decoys": ["Re2", "Kf8"],
        "explanation": "Re1# delivers checkmate right away on the 1st rank!",
    },
]

VERIFIED_LEARNING_JOURNEYS: List[Dict[str, Any]] = [
    {
        "topic_key": "journey_three_stages",
        "title_prefix": "Your Child's",
        "title_highlight": "Chess Journey!",
        "subtitle": "Every learner starts with a free live assessment so we match them to the exact right batch.",
        "stages": [
            {
                "level": "Beginner",
                "title": "Starter & Player",
                "desc": "Master piece movement, board vision, safe opening setups, and playing full games confidently.",
            },
            {
                "level": "Intermediate",
                "title": "Puzzle Strategist",
                "desc": "Sharpen tactical forks, pins, skewers, traps, and attacking plans to win more matches.",
            },
            {
                "level": "Advanced",
                "title": "Mastermind & Competitor",
                "desc": "Calculate deeper variations, master key endgames, and build calm tournament readiness.",
            },
        ],
        "cta_text": "Book a Free Trial Class",
    },
]


class ContentGenerationService:
    """Orchestrates category rotation, Gemini Free Tier + verified generation, Stockfish QA, and JSON storage."""

    def __init__(self, storage: Optional[JsonStorageService] = None) -> None:
        self.settings = get_settings()
        self.storage = storage or JsonStorageService()
        self.chess_verifier = ChessVerificationService()
        self.renderer = TemplateImageRenderer()
        self.caption_svc = CaptionService()
        self.quality_gate = QualityGateService()

    def active_ai_provider(self) -> str:
        if self.settings.gemini_api_key.strip():
            return f"gemini_free_tier ({self.settings.gemini_text_model})"
        return "verified_curriculum"

    def _try_gemini_polish(
        self,
        category: str,
        base_item: Dict[str, Any],
        topic_hint: Optional[str] = None,
    ) -> Tuple[Optional[Dict[str, str]], str]:
        if not self.settings.gemini_api_key.strip():
            return None, "verified_curriculum"

        prompt = (
            "You are the Morphy Chess Academy social media educator writing for children aged 5-15 and parents. "
            "Tone: friendly, warm, educational, premium. Max 2 emojis. Never invent prices, discounts, quotes, "
            "unsupported scientific claims, or student wins.\n"
            f"Category: {category}\n"
            f"Verified context JSON: {json.dumps(base_item, ensure_ascii=False)}\n"
            f"Optional hint: {topic_hint or ''}\n"
            "Return STRICT JSON with keys: hook, message, question (concise, accurate, engaging)."
        )
        try:
            from google import genai
            from google.genai import types

            client = genai.Client(
                api_key=self.settings.gemini_api_key.strip(),
                http_options=types.HttpOptions(timeout=15_000),
            )
            resp = client.models.generate_content(
                model=self.settings.gemini_text_model,
                contents=prompt,
            )
            raw = (resp.text or "").strip().removeprefix("```json").removesuffix("```").strip()
            parsed = json.loads(raw)
            if all(k in parsed and isinstance(parsed[k], str) and parsed[k].strip() for k in ("hook", "message", "question")):
                return parsed, f"gemini:{self.settings.gemini_text_model}"
        except Exception as exc:
            self.storage.append_log(
                "WARNING",
                "gemini_api",
                f"Gemini free-tier polish skipped (fallback to verified curriculum): {exc}",
            )
        return None, "verified_curriculum"

    @staticmethod
    def _recent_post_values(posts: List[Dict[str, Any]], cooldown_days: int, field: str) -> set[str]:
        cutoff = datetime.now(timezone.utc) - timedelta(days=cooldown_days)
        recent: set[str] = set()
        for p in posts:
            val = p.get(field)
            if not val:
                continue
            try:
                ts = datetime.fromisoformat(p["created_at_utc"])
                if ts >= cutoff:
                    recent.add(val)
            except Exception:
                continue
        return recent

    @classmethod
    def _recent_topic_keys(cls, posts: List[Dict[str, Any]], cooldown_days: int) -> set[str]:
        return cls._recent_post_values(posts, cooldown_days, "topic_key")

    def select_category(
        self,
        settings_data: Dict[str, Any],
        posts: List[Dict[str, Any]],
        requested_category: Optional[str] = None,
    ) -> str:
        if requested_category and requested_category != "auto":
            return requested_category

        weights: Dict[str, int] = dict(settings_data.get("automation", {}).get("category_weights", {}))
        if not settings_data.get("authorized_student_achievements"):
            weights.pop("student_achievements", None)

        recent_cat = posts[0]["category"] if posts else None
        candidates = [(c, w) for c, w in weights.items() if w > 0 and c != recent_cat]
        if not candidates:
            candidates = [(c, w) for c, w in weights.items() if w > 0]
        if not candidates:
            return "whats_your_move"

        cats, wts = zip(*candidates)
        return random.choices(cats, weights=wts, k=1)[0]

    @staticmethod
    def _pick_item(
        bank: List[Dict[str, Any]],
        recent_topics: set[str],
        difficulty: Optional[str] = None,
        topic_hint: Optional[str] = None,
        all_used_topics: Optional[set[str]] = None,
    ) -> Dict[str, Any]:
        pool = list(bank)
        if difficulty:
            d_match = [x for x in pool if x.get("difficulty", "").lower() == difficulty.lower()]
            if d_match:
                pool = d_match
        if topic_hint:
            low = topic_hint.lower()
            h_match = [x for x in pool if low in json.dumps(x).lower()]
            if h_match:
                pool = h_match
        if all_used_topics:
            never_used = [x for x in pool if x["topic_key"] not in all_used_topics]
            if never_used:
                return dict(never_used[0])
        fresh = [x for x in pool if x["topic_key"] not in recent_topics]
        return dict(fresh[0] if fresh else random.choice(pool))

    def _verify_board_item(
        self,
        fen: str,
        expected_best: Optional[str] = None,
        mistake_move: Optional[str] = None,
        require_engine: bool = True,
    ) -> ChessValidationResult:
        res = self.chess_verifier.verify_position(
            fen=fen,
            expected_best_move=expected_best,
            mistake_move=mistake_move,
            depth=14,
            require_engine=require_engine,
        )
        if not res.is_legal:
            raise ValueError(f"Stockfish chess verification failed: {'; '.join(res.errors)}")
        return res

    def generate_post(
        self,
        *,
        category: Optional[str] = None,
        difficulty: Optional[str] = None,
        topic_hint: Optional[str] = None,
        custom_fen: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Generate, Stockfish-verify, render 1080x1350 JPEG, run 10-point QA, and persist to data/*.json."""
        settings_data = self.storage.get_settings_data()
        brand_cfg = settings_data["brand"]
        templates_map = {t["code"]: t for t in settings_data["templates"]}
        content_history = self.storage.get_content_history()
        posts: List[Dict[str, Any]] = content_history.get("posts", [])

        chosen_cat = self.select_category(settings_data, posts, category)
        tpl_code = CATEGORY_TEMPLATE_MAP.get(chosen_cat)
        if not tpl_code or tpl_code not in templates_map:
            raise ValueError(f"Unsupported category '{chosen_cat}'.")
        template = templates_map[tpl_code]

        cooldown = int(settings_data.get("automation", {}).get("topic_cooldown_days", 7))
        recent_topics = self._recent_topic_keys(posts, cooldown)
        all_used_topics = {p.get("topic_key") for p in posts if p.get("topic_key")}
        recent_hashes = self._recent_post_values(posts, cooldown, "content_hash")
        existing_cap_hashes = {p.get("caption_hash") for p in posts}

        chess_verified = True
        chess_errors: List[str] = []
        chess_info: Optional[Dict[str, Any]] = None
        render_payload: Dict[str, Any] = {}
        topic_key = ""
        headline = ""
        subheadline = ""
        hook = ""
        message = ""
        question = ""
        cta_text = template["default_cta"]
        gen_source = "verified_curriculum"

        # ------------------------------------------------------------------
        # T01 — What's Your Move?
        # ------------------------------------------------------------------
        if chosen_cat == "whats_your_move":
            if custom_fen:
                candidates = [{
                    "topic_key": f"custom_{hashlib.md5(custom_fen.encode()).hexdigest()[:8]}",
                    "difficulty": difficulty or "Medium",
                    "theme": "Tactical Puzzle",
                    "fen": custom_fen,
                    "expected_best": None,
                    "hook_prefix": "Can you find the",
                    "hook_highlight": "winning move?",
                    "explanation": "Find the strongest engine-verified continuation on the board.",
                }]
            else:
                first = self._pick_item(
                    VERIFIED_PUZZLES,
                    recent_topics,
                    difficulty=difficulty,
                    topic_hint=topic_hint,
                    all_used_topics=all_used_topics,
                )
                unused_tail = [p for p in VERIFIED_PUZZLES if p["topic_key"] not in recent_topics and p["topic_key"] != first["topic_key"]]
                candidates = [first] + unused_tail[:3]

            verified_item = None
            val_res = None
            for cand in candidates[:4]:
                res = self.chess_verifier.verify_position(
                    fen=cand["fen"], expected_best_move=cand.get("expected_best"), depth=14, require_engine=True
                )
                if res.is_legal and res.best_move_san:
                    verified_item, val_res = cand, res
                    break
            if not verified_item or not val_res:
                raise ValueError("All chess puzzle candidates failed Stockfish verification.")

            chess_info = {
                "fen": val_res.fen, "side_to_move": val_res.side_to_move,
                "difficulty": verified_item.get("difficulty", "Medium"), "theme": verified_item.get("theme", "Tactics"),
                "best_move_uci": val_res.best_move_uci, "best_move_san": val_res.best_move_san,
                "pv_san": val_res.pv_san, "eval_cp": val_res.eval_cp, "mate_in": val_res.mate_in, "engine": val_res.engine_name,
            }
            topic_key = verified_item["topic_key"]
            headline = "What's Your Move?"
            subheadline = f"Find the best move for {val_res.side_to_move}!"
            render_payload = {
                "fen": val_res.fen, "side_to_move": val_res.side_to_move,
                "difficulty": verified_item.get("difficulty", "Medium"), "theme": verified_item.get("theme", "Tactics"),
                "board_orientation": val_res.side_to_move.lower(),
                "hook_prefix": verified_item["hook_prefix"], "hook_highlight": verified_item["hook_highlight"],
                "footer_text": template["default_footer"],
            }
            hook = f"♟️ {verified_item['theme']} Challenge! {val_res.side_to_move} to move — can you spot the best move?"
            message = f"Train pattern recognition, patience, and calculation.\n💡 Solution Check: {val_res.best_move_san} — {verified_item['explanation']}"
            question = f"What move would you play here for {val_res.side_to_move}? Drop your answer below! 👇"

        # ------------------------------------------------------------------
        # T02 — Chess Quotes
        # ------------------------------------------------------------------
        elif chosen_cat == "chess_quotes":
            item = self._pick_item(VERIFIED_QUOTES, recent_topics, topic_hint=topic_hint, all_used_topics=all_used_topics)
            topic_key = item["topic_key"]
            q_full = " ".join(p for p in (item.get("quote_before", ""), item.get("quote_highlight", ""), item.get("quote_after", "")) if p).strip()
            headline = q_full
            subheadline = f"— {item['attribution']}"
            render_payload = {**item, "cta_text": cta_text, "footer_text": template["default_footer"]}
            hook = f'✨ "{q_full}" — {item["attribution"]}'
            message = item["quote_reflection"]
            question = "Which chess habit has helped your child most — patience, focus, or resilience?"

        # ------------------------------------------------------------------
        # T03 — Chess Tips
        # ------------------------------------------------------------------
        elif chosen_cat == "chess_tips":
            item = self._pick_item(VERIFIED_TIPS, recent_topics, topic_hint=topic_hint, all_used_topics=all_used_topics)
            topic_key = item["topic_key"]
            fen = custom_fen or item.get("fen")
            if fen:
                self._verify_board_item(fen, require_engine=False)
            headline = f"{item['title_prefix']} {item['title_highlight']}"
            subheadline = item["subtitle"]
            render_payload = {**item, "fen": fen, "footer_text": template["default_footer"]}
            clean_bullets = [t.replace("<strong>", "").replace("</strong>", "") for t in item["quick_tips"]]
            hook = f"♟️ Chess Tip for Young Players: {headline}"
            message = f"{subheadline}\n\nQuick checklist:\n• " + "\n• ".join(clean_bullets)
            question = "Which of these opening habits does your child remember in every game?"

        # ------------------------------------------------------------------
        # T04 — Chess Facts
        # ------------------------------------------------------------------
        elif chosen_cat == "chess_facts":
            item = self._pick_item(VERIFIED_FACTS, recent_topics, topic_hint=topic_hint, all_used_topics=all_used_topics)
            topic_key = item["topic_key"]
            fen = item.get("fen")
            if fen:
                self._verify_board_item(fen, require_engine=False)
            headline = f"{item['title_prefix']} {item['title_highlight']}"
            subheadline = item["fact_body"]
            render_payload = {**item, "fen": fen, "footer_text": template["default_footer"]}
            hook = f"🧠 Chess Fact: {headline}"
            message = f"{subheadline}\n\n• " + "\n• ".join(item["key_points"])
            question = "Did you already know this chess fact, or was it something new today?"

        # ------------------------------------------------------------------
        # T05 — Chess Learning / Educational Content
        # ------------------------------------------------------------------
        elif chosen_cat == "chess_learning":
            item = self._pick_item(VERIFIED_LEARNING, recent_topics, topic_hint=topic_hint, all_used_topics=all_used_topics)
            val_res = self._verify_board_item(item["fen"], require_engine=True)
            chess_info = {"fen": val_res.fen, "side_to_move": val_res.side_to_move, "best_move_san": val_res.best_move_san, "engine": val_res.engine_name}
            topic_key = item["topic_key"]
            headline = f"{item['title_prefix']} {item['title_highlight']}"
            subheadline = item["subtitle"]
            render_payload = {**item, "fen": val_res.fen, "footer_text": template["default_footer"]}
            hook = f"📘 Chess Lesson: {headline}"
            message = f"{subheadline}\n\n" + "\n".join(f"{i+1}. {s['title']}: {s['desc']}" for i, s in enumerate(item["steps"]))
            question = "Which step helps your child pause and avoid quick blunders most?"

        # ------------------------------------------------------------------
        # T06 — Chess Mistakes
        # ------------------------------------------------------------------
        elif chosen_cat == "chess_mistakes":
            item = self._pick_item(VERIFIED_MISTAKES, recent_topics, topic_hint=topic_hint, all_used_topics=all_used_topics)
            val_res = self._verify_board_item(custom_fen or item["fen"], expected_best=item["better_move"], mistake_move=item["mistake_move"], require_engine=True)
            if not val_res.mistake_check or not val_res.mistake_check.get("confirmed_mistake"):
                raise ValueError("Mistake move was not confirmed worse by Stockfish.")
            chess_info = {
                "fen": val_res.fen, "side_to_move": val_res.side_to_move,
                "mistake_move_uci": val_res.mistake_check["mistake_uci"], "mistake_move_san": val_res.mistake_check["mistake_san"],
                "best_move_uci": val_res.best_move_uci, "best_move_san": val_res.best_move_san,
                "cp_loss": val_res.mistake_check.get("cp_loss"), "engine": val_res.engine_name,
            }
            topic_key = item["topic_key"]
            headline = "Don't Make This Mistake!"
            subheadline = item["subtitle"]
            render_payload = {
                **item, "fen": val_res.fen, "side_to_move": val_res.side_to_move,
                "mistake_move_san": chess_info["mistake_move_san"], "mistake_move_uci": chess_info["mistake_move_uci"],
                "best_move_san": val_res.best_move_san, "best_move_uci": val_res.best_move_uci,
                "footer_text": template["default_footer"],
            }
            hook = f"⚠️ Beginner Chess Mistake: Why {chess_info['mistake_move_san']} gets punished!"
            message = f"Avoid: {item['mistake_note']}\nBetter move ({val_res.best_move_san}): {item['best_note']}"
            question = "Have you ever seen a similar trap in your games? Share what helped you spot it!"

        # ------------------------------------------------------------------
        # T07 — Student Achievements (Strictly Authorized Only)
        # ------------------------------------------------------------------
        elif chosen_cat == "student_achievements":
            authorized = settings_data.get("authorized_student_achievements", [])
            if not authorized:
                raise ValueError(
                    "Student Achievements requires an authorized entry in data/settings.json['authorized_student_achievements'] "
                    "and an authorized photo under assets/authorized_students/. Fabricating student achievements is blocked."
                )
            item = dict(authorized[0])
            topic_key = item["topic_key"]
            headline = item["headline"]
            subheadline = item["description"]
            render_payload = {
                "title_prefix": "Congratulations,",
                "title_highlight": item.get("student_label", "Champion!"),
                "milestone_badge": item.get("milestone_badge", "Academy Milestone"),
                "description": subheadline,
                "coach_note": item.get("coach_note", "Authorized Student Spotlight"),
                "visual_path": item["visual_path"],
                "footer_text": template["default_footer"],
            }
            hook = f"🏆 Student Spotlight: {headline}"
            message = subheadline
            question = "Join us in celebrating our young chess thinker in the comments!"

        # ------------------------------------------------------------------
        # T08 — Opening Strategy
        # ------------------------------------------------------------------
        elif chosen_cat == "opening_strategy":
            item = self._pick_item(VERIFIED_OPENINGS, recent_topics, topic_hint=topic_hint, all_used_topics=all_used_topics)
            val_res = self._verify_board_item(item["fen"], require_engine=True)
            chess_info = {"fen": val_res.fen, "side_to_move": val_res.side_to_move, "best_move_san": val_res.best_move_san, "engine": val_res.engine_name}
            topic_key = item["topic_key"]
            headline = f"{item['title_prefix']} {item['title_highlight']}"
            subheadline = item["opening_moves"]
            render_payload = {**item, "fen": val_res.fen, "footer_text": template["default_footer"]}
            hook = f"♟️ Opening Strategy ({item['opening_moves']}): {headline}"
            message = f"Main Idea: {item['main_goal']}\nCoach Watch-Out: {item['watch_out']}"
            question = "Which chess opening does your child enjoy playing most as White?"

        # ------------------------------------------------------------------
        # T09 — Tactical Puzzle
        # ------------------------------------------------------------------
        elif chosen_cat == "tactical_puzzle":
            item = self._pick_item(
                VERIFIED_TACTICAL_PUZZLES,
                recent_topics,
                difficulty=difficulty,
                topic_hint=topic_hint,
                all_used_topics=all_used_topics,
            )
            val_res = self._verify_board_item(item["fen"], expected_best=item["expected_best"], require_engine=True)
            chess_info = {
                "fen": val_res.fen, "side_to_move": val_res.side_to_move, "theme": item["theme"],
                "best_move_uci": val_res.best_move_uci, "best_move_san": val_res.best_move_san,
                "pv_san": val_res.pv_san, "eval_cp": val_res.eval_cp, "mate_in": val_res.mate_in, "engine": val_res.engine_name,
            }
            topic_key = item["topic_key"]
            headline = item["headline"]
            subheadline = item["puzzle_question"]
            render_payload = {
                **item, "fen": val_res.fen, "side_to_move": val_res.side_to_move,
                "board_orientation": val_res.side_to_move.lower(), "footer_text": template["default_footer"],
            }
            hook = f"⚡ Tactical Puzzle ({item['theme']}): {headline}"
            message = f"{item['puzzle_question']}\n\n💡 Verified Solution: {val_res.best_move_san} — {item['explanation']}"
            question = f"Can you calculate {val_res.side_to_move}'s winning shot? Drop your move below!"

        # ------------------------------------------------------------------
        # T10 — Chess Myth vs Fact
        # ------------------------------------------------------------------
        elif chosen_cat == "myth_vs_fact":
            item = self._pick_item(VERIFIED_MYTH_VS_FACT, recent_topics, topic_hint=topic_hint, all_used_topics=all_used_topics)
            topic_key = item["topic_key"]
            headline = f"Myth vs Fact: {item['fact_statement']}"
            subheadline = item["myth_statement"]
            render_payload = {**item, "footer_text": template["default_footer"]}
            hook = f"🔍 Chess Myth vs Fact: \"{item['myth_statement']}\""
            message = f"Truth: {item['fact_statement']}\n{item['fact_reason']}"
            question = "Did you hear this chess myth when you first learned the game?"

        # ------------------------------------------------------------------
        # T11 — Chess Vocabulary
        # ------------------------------------------------------------------
        elif chosen_cat == "chess_vocabulary":
            item = self._pick_item(VERIFIED_VOCABULARY, recent_topics, topic_hint=topic_hint, all_used_topics=all_used_topics)
            val_res = self._verify_board_item(item["fen"], expected_best=item.get("expected_best"), require_engine=True)
            chess_info = {"fen": val_res.fen, "side_to_move": val_res.side_to_move, "best_move_san": val_res.best_move_san, "engine": val_res.engine_name}
            topic_key = item["topic_key"]
            headline = f"Chess Vocabulary: {item['term']}"
            subheadline = item["definition"]
            render_payload = {**item, "fen": val_res.fen, "side_to_move": val_res.side_to_move, "footer_text": template["default_footer"]}
            hook = f"📖 Chess Word of the Day: {item['term']}!"
            message = f"{item['definition']}\n\nHow to spot it:\n• " + "\n• ".join(item["spot_tips"])
            question = f"Can you spot a {item['term']} in your next match?"

        # ------------------------------------------------------------------
        # T12 — Endgame Masterclass
        # ------------------------------------------------------------------
        elif chosen_cat == "endgame_masterclass":
            item = self._pick_item(VERIFIED_ENDGAMES, recent_topics, topic_hint=topic_hint, all_used_topics=all_used_topics)
            val_res = self._verify_board_item(item["fen"], expected_best=item.get("expected_best"), require_engine=True)
            chess_info = {"fen": val_res.fen, "side_to_move": val_res.side_to_move, "best_move_san": val_res.best_move_san, "engine": val_res.engine_name}
            topic_key = item["topic_key"]
            headline = f"{item['title_prefix']} {item['title_highlight']}"
            subheadline = item["golden_rule"]
            render_payload = {**item, "fen": val_res.fen, "side_to_move": val_res.side_to_move, "footer_text": template["default_footer"]}
            hook = f"🏁 Endgame Masterclass: {headline}"
            message = f"Golden Rule: {item['golden_rule']}\n\nPlan:\n• " + "\n• ".join(item["plan_steps"])
            question = "Do you enjoy calm endgame calculation or sharp middle-game attacks more?"

        # ------------------------------------------------------------------
        # T13 — Parent Education
        # ------------------------------------------------------------------
        elif chosen_cat == "parent_education":
            item = self._pick_item(VERIFIED_PARENT_EDUCATION, recent_topics, topic_hint=topic_hint, all_used_topics=all_used_topics)
            topic_key = item["topic_key"]
            headline = f"{item['title_prefix']} {item['title_highlight']}"
            subheadline = item["subtitle"]
            render_payload = {**item, "cta_text": cta_text, "footer_text": template["default_footer"]}
            hook = f"👨‍👩‍👧‍👦 For Parents: {headline}"
            message = f"{subheadline}\n\n" + "\n".join(f"• {s['title']}: {s['desc']}" for s in item["skills"])
            question = "Which skill would you love to see your child develop most this year?"

        # ------------------------------------------------------------------
        # T14 — Chess Challenge (Verified A/B/C Choice)
        # ------------------------------------------------------------------
        elif chosen_cat == "chess_challenge":
            item = self._pick_item(VERIFIED_CHALLENGES, recent_topics, topic_hint=topic_hint, all_used_topics=all_used_topics)
            val_res = self._verify_board_item(item["fen"], expected_best=item["expected_best"], require_engine=True)
            board = chess.Board(val_res.fen)
            legal_decoys = []
            for d in item.get("decoys", []):
                try:
                    mv = board.parse_san(d)
                    if mv in board.legal_moves and board.san(mv) != val_res.best_move_san:
                        legal_decoys.append(board.san(mv))
                except Exception:
                    continue
            for mv in board.legal_moves:
                if len(legal_decoys) >= 2:
                    break
                s = board.san(mv)
                if s != val_res.best_move_san and s not in legal_decoys:
                    legal_decoys.append(s)

            raw_opts = [val_res.best_move_san] + legal_decoys[:2]
            rot = len(posts) % len(raw_opts)
            rotated = raw_opts[rot:] + raw_opts[:rot]
            options = [{"label": lbl, "move_san": mv.rstrip("#+")} for lbl, mv in zip(["A", "B", "C"], rotated)]
            best_clean = val_res.best_move_san.rstrip("#+")
            correct_lbl = next(o["label"] for o in options if o["move_san"] == best_clean)

            chess_info = {
                "fen": val_res.fen, "side_to_move": val_res.side_to_move,
                "best_move_san": val_res.best_move_san, "correct_option": correct_lbl,
                "options": options, "engine": val_res.engine_name,
            }
            topic_key = item["topic_key"]
            headline = f"{item['title_prefix']} {item['title_highlight']}"
            subheadline = f"{item['challenge_type']} — {val_res.side_to_move} to move!"
            render_payload = {
                **item, "fen": val_res.fen, "side_to_move": val_res.side_to_move,
                "options": options, "footer_text": template["default_footer"],
            }
            hook = f"🎯 {item['challenge_type']}: {val_res.side_to_move} to play — A, B, or C?"
            message = (
                "Options: " + " | ".join(f"{o['label']}) {o['move_san']}" for o in options)
                + f"\n\n💡 Answer: {correct_lbl}) {val_res.best_move_san} — {item['explanation']}"
            )
            question = "Drop A, B, or C in the comments before peeking at the answer! 👇"

        # ------------------------------------------------------------------
        # T15 — Academy / Learning Journey (and 'promotional' alias)
        # ------------------------------------------------------------------
        elif chosen_cat in {"learning_journey", "promotional"}:
            item = self._pick_item(VERIFIED_LEARNING_JOURNEYS, recent_topics, topic_hint=topic_hint, all_used_topics=all_used_topics)
            topic_key = item["topic_key"]
            headline = f"{item['title_prefix']} {item['title_highlight']}"
            subheadline = item["subtitle"]
            render_payload = {**item, "cta_text": cta_text, "footer_text": template["default_footer"]}
            hook = f"♟️ {headline} — Live Online Chess Classes for Ages 5–15!"
            message = (
                f"{subheadline}\n\n"
                + "\n".join(f"• {s['level']} ({s['title']}): {s['desc']}" for s in item["stages"])
                + "\n\nMax 1:6 small batches • 100% live interactive Zoom • FIDE-certified coaches."
            )
            question = "Which stage fits your child's current chess experience?"

        else:
            raise ValueError(f"Unsupported category '{chosen_cat}'.")

        # Optional Gemini free-tier polish for editorial categories
        if chosen_cat not in {"student_achievements", "learning_journey", "promotional"}:
            ai_copy, gen_source = self._try_gemini_polish(chosen_cat, {"headline": headline, "subheadline": subheadline}, topic_hint)
            if ai_copy and chosen_cat not in {"chess_challenge"}:
                hook = ai_copy["hook"]
                question = ai_copy["question"]

        parts, tags_list, hashtags_text, full_caption = self.caption_svc.build_caption(
            category=chosen_cat,
            hook=hook,
            message=message,
            question=question,
            cta=cta_text if chosen_cat in {"learning_journey", "promotional", "parent_education"} else None,
            seed_offset=len(posts),
        )
        cap_hash = self.caption_svc.hash_caption(full_caption)
        if cap_hash in existing_cap_hashes:
            parts, tags_list, hashtags_text, full_caption = self.caption_svc.build_caption(
                category=chosen_cat,
                hook=f"{hook} (Edition #{len(posts) + 1})",
                message=message,
                question=question,
                seed_offset=len(posts) + 3,
            )
            cap_hash = self.caption_svc.hash_caption(full_caption)

        post_uid = uuid.uuid4().hex[:12]
        now_utc = datetime.now(timezone.utc)
        now_ist = now_utc.astimezone(ZoneInfo("Asia/Kolkata"))
        month_dir = now_ist.strftime("%Y-%m")
        rel_repo_path = f"generated/posts/{month_dir}/{now_ist.strftime('%Y%m%d')}_{post_uid}_{tpl_code}.jpg"
        out_path = self.settings.project_root / rel_repo_path

        self.renderer.render_post_image(
            template_code=tpl_code,
            template_html_name=template["html_filename"],
            payload=render_payload,
            brand_cfg=brand_cfg,
            output_path=out_path,
        )

        content_hash = hashlib.sha256(
            f"{chosen_cat}::{topic_key}::{headline}::{render_payload.get('fen', post_uid)}".encode("utf-8")
        ).hexdigest()
        qa = self.quality_gate.evaluate(
            image_path=out_path,
            category=chosen_cat,
            template_code=tpl_code,
            headline=headline,
            subheadline=subheadline,
            cta_text=parts["cta"],
            full_caption=full_caption,
            hashtags=tags_list,
            brand_cfg=brand_cfg,
            chess_verified=chess_verified,
            chess_errors=chess_errors,
            is_duplicate_content=(content_hash in recent_hashes),
            is_duplicate_caption=(cap_hash in existing_cap_hashes),
        )

        post_record: Dict[str, Any] = {
            "post_uid": post_uid,
            "category": chosen_cat,
            "template_code": tpl_code,
            "template_name": template["name"],
            "topic_key": topic_key,
            "headline": headline,
            "subheadline": subheadline,
            "caption": full_caption,
            "caption_parts": parts,
            "hashtags": tags_list,
            "hashtags_text": hashtags_text,
            "image_repo_path": rel_repo_path,
            "image_public_url": None,
            "chess_verification": chess_info,
            "quality_report": qa.to_dict(),
            "status": "ready_to_publish" if qa.passed else "failed",
            "generation_source": gen_source,
            "content_hash": content_hash,
            "caption_hash": cap_hash,
            "created_at_utc": now_utc.isoformat(),
            "created_at_ist": now_ist.isoformat(),
            "created_date_ist": now_ist.strftime("%Y-%m-%d"),
            "ig_media_id": None,
            "ig_permalink": None,
        }

        posts.insert(0, post_record)
        content_history["posts"] = posts
        self.storage.save_content_history(content_history)

        state = self.storage.get_publishing_state()
        state["last_run_utc"] = now_utc.isoformat()
        state["last_run_ist"] = now_ist.isoformat()
        state["last_generated_date_ist"] = now_ist.strftime("%Y-%m-%d")
        state["last_generated_post_uid"] = post_uid
        state["last_status"] = "generated" if qa.passed else "qa_failed"
        if qa.passed and post_uid not in state.get("pending_publish_uids", []):
            state.setdefault("pending_publish_uids", []).insert(0, post_uid)
        self.storage.save_publishing_state(state)

        self.storage.append_log(
            "INFO" if qa.passed else "ERROR",
            "content_generation",
            f"Generated {tpl_code} post '{headline}' ({post_uid}) — QA {qa.score}/100",
            post_uid=post_uid,
            details={"category": chosen_cat, "source": gen_source, "failures": qa.failures},
        )
        return post_record
