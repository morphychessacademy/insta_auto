"""Structured 5-part Instagram caption and rotating hashtag generator across all 15 categories."""

from __future__ import annotations

import hashlib
from typing import Dict, List, Tuple

CATEGORY_HASHTAG_POOLS: Dict[str, List[str]] = {
    "whats_your_move": [
        "#MorphyChessAcademy", "#ChessPuzzle", "#ChessTactics", "#ChessForKids",
        "#LearnChess", "#ChessTraining", "#DailyChessPuzzle", "#ThinkPlanMove",
    ],
    "chess_quotes": [
        "#MorphyChessAcademy", "#ChessQuotes", "#ChessWisdom", "#ChessMindset",
        "#ChessForKids", "#GrowthMindset", "#StrategicThinking", "#BuildBetterThinkers",
    ],
    "chess_tips": [
        "#MorphyChessAcademy", "#ChessTips", "#LearnChess", "#BeginnerChess",
        "#ChessForKids", "#ChessStrategy", "#ChessCoaching", "#KidsChess",
    ],
    "chess_facts": [
        "#MorphyChessAcademy", "#ChessFacts", "#ChessHistory", "#DidYouKnow",
        "#ChessKnowledge", "#ChessForKids", "#LearnChess", "#ChessEducation",
    ],
    "chess_learning": [
        "#MorphyChessAcademy", "#ChessLessons", "#LearnChess", "#ChessForBeginners",
        "#ChessForKids", "#ChessEducation", "#ChessFundamentals", "#KidsChess",
    ],
    "chess_mistakes": [
        "#MorphyChessAcademy", "#ChessMistakes", "#BeginnerChessTips", "#ChessForBeginners",
        "#ChessForKids", "#ChessImprovement", "#LearnChess", "#ChessCoaching",
    ],
    "student_achievements": [
        "#MorphyChessAcademy", "#StudentSpotlight", "#YoungChessPlayers", "#ChessProgress",
        "#KidsChess", "#ChessCommunity", "#BuildBetterThinkers",
    ],
    "opening_strategy": [
        "#MorphyChessAcademy", "#ChessOpenings", "#OpeningPrinciples", "#ChessStrategy",
        "#LearnChess", "#ChessForKids", "#ChessCoaching", "#YouthChess",
    ],
    "tactical_puzzle": [
        "#MorphyChessAcademy", "#ChessTactics", "#ChessPuzzle", "#TacticalVision",
        "#ChessTraining", "#ChessForKids", "#CalculateAhead", "#DailyChess",
    ],
    "myth_vs_fact": [
        "#MorphyChessAcademy", "#ChessMyths", "#ChessFacts", "#ChessTips",
        "#LearnChess", "#ChessForParents", "#ChessEducation", "#ChessForKids",
    ],
    "chess_vocabulary": [
        "#MorphyChessAcademy", "#ChessVocabulary", "#ChessTerms", "#LearnChess",
        "#ChessForKids", "#ChessTactics", "#BeginnerChess", "#ChessEducation",
    ],
    "endgame_masterclass": [
        "#MorphyChessAcademy", "#ChessEndgame", "#EndgameMastery", "#ChessStrategy",
        "#LearnChess", "#ChessCoaching", "#ChessForKids", "#PawnEndgame",
    ],
    "parent_education": [
        "#MorphyChessAcademy", "#ParentingTips", "#ChessForKids", "#KidsFocus",
        "#OnlineChessClasses", "#CognitiveGrowth", "#ScreenTimeThatCounts", "#KidsEducation",
    ],
    "chess_challenge": [
        "#MorphyChessAcademy", "#ChessChallenge", "#DailyChessChallenge", "#MateInOne",
        "#ChessPuzzle", "#ChessForKids", "#LearnChess", "#ThinkPlanMove",
    ],
    "learning_journey": [
        "#MorphyChessAcademy", "#OnlineChessClasses", "#FreeChessTrial", "#ChessForKids",
        "#FIDECoaches", "#LearnChessOnline", "#YouthChess", "#BuildBetterThinkers",
    ],
    "promotional": [
        "#MorphyChessAcademy", "#OnlineChessClasses", "#FreeChessTrial", "#ChessForKids",
        "#FIDECoaches", "#LearnChessOnline", "#KidsEnrichment", "#ChessEducation",
    ],
}

CTAS_BY_CATEGORY: Dict[str, str] = {
    "whats_your_move": "Book a Free Trial Class at morphychessacademy.com to sharpen tactical vision!",
    "chess_quotes": "Start your child's chess journey — Book a Free Trial Class at morphychessacademy.com!",
    "chess_tips": "Help your child master the fundamentals — Book a Free Trial Class at morphychessacademy.com!",
    "chess_facts": "Inspire curious young minds — Book a Free Trial Class at morphychessacademy.com!",
    "chess_learning": "Learn structured chess step by step — Book a Free Trial Class at morphychessacademy.com!",
    "chess_mistakes": "Train smart thinking habits with live coaches — Book a Free Trial Class at morphychessacademy.com!",
    "student_achievements": "Help your child grow step by step — Book a Free Trial Class at morphychessacademy.com!",
    "opening_strategy": "Build rock-solid openings with live coaches — Book a Free Trial Class at morphychessacademy.com!",
    "tactical_puzzle": "Practice tactical puzzles live with FIDE-certified coaches at morphychessacademy.com!",
    "myth_vs_fact": "Learn smart chess habits from day one — Book a Free Trial Class at morphychessacademy.com!",
    "chess_vocabulary": "Master essential chess motifs with Morphy Chess Academy — Book a Free Trial Class today!",
    "endgame_masterclass": "Turn small advantages into wins — Book a Free Trial Class at morphychessacademy.com!",
    "parent_education": "Book a Free Trial Class today at morphychessacademy.com!",
    "chess_challenge": "Challenge your mind every day — Book a Free Trial Class at morphychessacademy.com!",
    "learning_journey": "Book a Free Trial Class today at morphychessacademy.com!",
    "promotional": "Book a Free Trial Class today at morphychessacademy.com!",
}


class CaptionService:
    """Generates unique, child-and-parent-friendly 5-part Instagram captions."""

    @staticmethod
    def hash_caption(text: str) -> str:
        normalized = " ".join(text.lower().split())
        return hashlib.sha256(normalized.encode("utf-8")).hexdigest()

    def build_caption(
        self,
        *,
        category: str,
        hook: str,
        message: str,
        question: str,
        cta: str | None = None,
        seed_offset: int = 0,
        extra_tags: List[str] | None = None,
    ) -> Tuple[Dict[str, str], List[str], str, str]:
        pool = CATEGORY_HASHTAG_POOLS.get(category, CATEGORY_HASHTAG_POOLS["chess_tips"])
        selected: List[str] = ["#MorphyChessAcademy"]
        pool_rest = [t for t in pool if t != "#MorphyChessAcademy"]
        for i in range(min(5, len(pool_rest))):
            tag = pool_rest[(i + seed_offset) % len(pool_rest)]
            if tag not in selected:
                selected.append(tag)
        if extra_tags:
            for t in extra_tags:
                clean = t if t.startswith("#") else f"#{t.replace(' ', '')}"
                if clean not in selected and len(selected) < 8:
                    selected.append(clean)

        final_cta = cta or CTAS_BY_CATEGORY.get(category, CTAS_BY_CATEGORY["learning_journey"])
        hashtags_text = " ".join(selected)
        full_caption = (
            f"{hook.strip()}\n\n"
            f"{message.strip()}\n\n"
            f"{question.strip()}\n\n"
            f"{final_cta.strip()}\n\n"
            f"{hashtags_text}"
        )
        parts = {
            "hook": hook.strip(),
            "message": message.strip(),
            "question": question.strip(),
            "cta": final_cta.strip(),
        }
        return parts, selected, hashtags_text, full_caption
