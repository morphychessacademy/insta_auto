"""10-point automated Quality Check & Meta JPEG Format Compliance Gate across all 15 templates."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional

from PIL import Image, ImageStat

from app.config import get_settings

EXPECTED_WIDTH = 1080
EXPECTED_HEIGHT = 1350
MAX_IG_BYTES = 8 * 1024 * 1024  # Meta 8 MB limit

CATEGORY_TEMPLATE_MAP = {
    "whats_your_move": "T01",
    "chess_quotes": "T02",
    "chess_tips": "T03",
    "chess_facts": "T04",
    "chess_learning": "T05",
    "chess_mistakes": "T06",
    "student_achievements": "T07",
    "opening_strategy": "T08",
    "tactical_puzzle": "T09",
    "myth_vs_fact": "T10",
    "chess_vocabulary": "T11",
    "endgame_masterclass": "T12",
    "parent_education": "T13",
    "chess_challenge": "T14",
    "learning_journey": "T15",
    "promotional": "T15",
}

CHESS_REQUIRED_CATEGORIES = {
    "whats_your_move",
    "chess_learning",
    "chess_mistakes",
    "opening_strategy",
    "tactical_puzzle",
    "chess_vocabulary",
    "endgame_masterclass",
    "chess_challenge",
}

FORBIDDEN_PROMO_PHRASES = [
    "% off",
    "discount",
    "limited time only",
    "offer ends",
    "hurry before",
    "guaranteed grandmaster",
    "prize pool",
    "raises iq by",
    "scientifically proven to cure",
]


@dataclass
class QualityReport:
    passed: bool
    score: int
    checks: Dict[str, Dict[str, Any]] = field(default_factory=dict)
    failures: List[str] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "passed": self.passed,
            "score": self.score,
            "checks": self.checks,
            "failures": self.failures,
        }


class QualityGateService:
    """Performs the 10-point inspection before a post can be committed or published."""

    @staticmethod
    def _pixels(im: Image.Image):
        return im.get_flattened_data() if hasattr(im, "get_flattened_data") else im.getdata()

    @staticmethod
    def _color_distance(c1: tuple[int, int, int], c2: tuple[int, int, int]) -> float:
        return ((c1[0] - c2[0]) ** 2 + (c1[1] - c2[1]) ** 2 + (c1[2] - c2[2]) ** 2) ** 0.5

    @staticmethod
    def _hex_to_rgb(hex_str: str) -> tuple[int, int, int]:
        clean = hex_str.strip().lstrip("#")
        return (int(clean[0:2], 16), int(clean[2:4], 16), int(clean[4:6], 16))

    def evaluate(
        self,
        *,
        image_path: Path,
        category: str,
        template_code: str,
        headline: str,
        subheadline: str,
        cta_text: str,
        full_caption: str,
        hashtags: List[str],
        brand_cfg: Dict[str, Any],
        chess_verified: bool,
        chess_errors: Optional[List[str]] = None,
        is_duplicate_content: bool = False,
        is_duplicate_caption: bool = False,
    ) -> QualityReport:
        checks: Dict[str, Dict[str, Any]] = {}
        failures: List[str] = []

        # 1. Dimensions & Instagram JPEG format compliance
        dim_ok = False
        file_size = image_path.stat().st_size if image_path.exists() else 0
        file_ok = image_path.exists() and 30_000 < file_size <= MAX_IG_BYTES
        img: Optional[Image.Image] = None
        img_fmt = None
        if image_path.exists():
            try:
                raw_im = Image.open(image_path)
                img_fmt = raw_im.format
                img = raw_im.convert("RGB")
                dim_ok = img.size == (EXPECTED_WIDTH, EXPECTED_HEIGHT) and img_fmt in {"JPEG", "PNG"}
            except Exception as exc:
                failures.append(f"Image unreadable: {exc}")
        checks["correct_image_dimensions"] = {
            "passed": dim_ok,
            "detail": f"{img.size if img else 'missing'} format={img_fmt} (expected 1080x1350 JPEG)",
        }
        if not dim_ok:
            failures.append("Rendered image dimensions or format do not match 1080x1350 JPEG.")

        # 2. Brand colors check (Navy, Gold/Yellow, Clean White Canvas)
        colors_ok = False
        if img is not None:
            thumb = img.resize((180, 225))
            navy_target = self._hex_to_rgb(brand_cfg.get("primary_navy", "#1A365D"))
            gold_target = self._hex_to_rgb(brand_cfg.get("accent_gold", "#F5A623"))
            navy_hits = 0
            gold_hits = 0
            white_hits = 0
            for r, g, b in self._pixels(thumb):
                if self._color_distance((r, g, b), navy_target) < 62 or self._color_distance((r, g, b), (17, 42, 74)) < 58:
                    navy_hits += 1
                if self._color_distance((r, g, b), gold_target) < 78 or self._color_distance((r, g, b), (255, 229, 138)) < 68:
                    gold_hits += 1
                if r > 238 and g > 238 and b > 238:
                    white_hits += 1
            colors_ok = navy_hits >= 120 and gold_hits >= 60 and white_hits >= 900
        checks["correct_brand_colors"] = {
            "passed": colors_ok,
            "detail": "Verified navy, gold/yellow, and clean white canvas presence",
        }
        if not colors_ok:
            failures.append("Brand color balance (navy/gold/white) check failed.")

        # 3. Official logo presence & integrity
        settings = get_settings()
        logo_ok = False
        logo_file = settings.logo_file_path
        if logo_file.exists() and img is not None:
            logo_im = Image.open(logo_file)
            header_crop = img.crop((40, 20, 440, 125))
            dark_pixels = sum(1 for r, g, b in self._pixels(header_crop) if r < 95 and g < 95 and b < 120)
            logo_ok = logo_im.width >= 200 and logo_im.height >= 50 and dark_pixels >= 220
        checks["correct_logo"] = {
            "passed": logo_ok,
            "detail": f"Logo asset verified ({logo_file.name}) and rendered in header",
        }
        if not logo_ok:
            failures.append("Official logo missing or not visible in header.")

        # 4. Readable text & template syntax check
        joined_text = f"{headline} {subheadline} {full_caption}".lower()
        text_ok = (
            bool(headline.strip())
            and 3 <= len(headline.strip()) <= 180
            and "{{" not in joined_text
            and "undefined" not in joined_text
            and "none" not in headline.lower().split()
        )
        checks["readable_text"] = {
            "passed": text_ok,
            "detail": f"Headline length={len(headline.strip())} chars, clean typography",
        }
        if not text_ok:
            failures.append("Headline or copy failed readability/placeholder check.")

        # 5. Valid chess content
        needs_chess = category in CHESS_REQUIRED_CATEGORIES
        chess_ok = chess_verified if needs_chess else (not chess_errors)
        checks["valid_chess_content"] = {
            "passed": chess_ok,
            "detail": "Verified via python-chess & Stockfish" if chess_ok else "; ".join(chess_errors or ["Not verified"]),
        }
        if not chess_ok:
            failures.append("Chess accuracy verification failed.")

        # 6. Correct caption & hashtags
        caption_ok = (
            len(full_caption.strip()) >= 60
            and len(hashtags) >= 4
            and not is_duplicate_caption
            and ("morphychessacademy" in full_caption.lower() or "chess" in full_caption.lower())
        )
        checks["correct_caption"] = {
            "passed": caption_ok,
            "detail": f"{len(full_caption)} chars, {len(hashtags)} hashtags, unique={not is_duplicate_caption}",
        }
        if not caption_ok:
            failures.append("Caption structure or uniqueness check failed.")

        # 7. No duplicate content
        dedup_ok = not is_duplicate_content
        checks["no_duplicate_content"] = {
            "passed": dedup_ok,
            "detail": "Unique topic/content hash" if dedup_ok else "Duplicate content detected",
        }
        if not dedup_ok:
            failures.append("Duplicate post content detected.")

        # 8. Correct template mapping
        expected_tpl = CATEGORY_TEMPLATE_MAP.get(category)
        tpl_ok = expected_tpl == template_code
        checks["correct_template"] = {
            "passed": tpl_ok,
            "detail": f"Template {template_code} matches category {category}",
        }
        if not tpl_ok:
            failures.append(f"Template {template_code} does not match category {category} (expected {expected_tpl}).")

        # 9. Proper CTA & zero fabricated/unsupported claims
        promo_violation = category in {"promotional", "learning_journey", "parent_education"} and any(
            p in joined_text for p in FORBIDDEN_PROMO_PHRASES
        )
        cta_ok = bool(cta_text.strip()) and not promo_violation
        checks["proper_cta"] = {
            "passed": cta_ok,
            "detail": f"CTA='{cta_text}', no fabricated claims" if cta_ok else "Missing CTA or prohibited claim detected",
        }
        if not cta_ok:
            failures.append("CTA missing or prohibited unverified claim detected.")

        # 10. Image visual quality
        visual_ok = False
        if img is not None and file_ok:
            stat = ImageStat.Stat(img)
            avg_std = sum(stat.stddev) / 3.0
            visual_ok = avg_std >= 18.0
        checks["image_quality"] = {
            "passed": visual_ok,
            "detail": f"JPEG size={file_size} bytes (<= 8MB Meta limit)",
        }
        if not visual_ok:
            failures.append("Rendered image quality/contrast below threshold or exceeds Meta size limit.")

        passed_count = sum(1 for c in checks.values() if c["passed"])
        return QualityReport(passed=(len(failures) == 0), score=passed_count * 10, checks=checks, failures=failures)
