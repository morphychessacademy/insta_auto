"""Tests for all 15 HTML templates, SVG board rendering, and 10-point Quality Gate."""

from __future__ import annotations

import sys
from pathlib import Path

from PIL import Image

BACKEND_ROOT = Path(__file__).resolve().parent.parent / "backend"
PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))

from app.services.image_renderer import TemplateImageRenderer
from app.services.quality_gate import QualityGateService
from app.services.storage_service import DEFAULT_SETTINGS
from app.services.svg_board import ARROW_GOOD, ARROW_MISTAKE, render_chessboard_svg


def test_all_15_template_files_exist():
    tpl_dir = PROJECT_ROOT / "assets" / "templates"
    assert (tpl_dir / "base.css").exists()
    for tpl in DEFAULT_SETTINGS["templates"]:
        assert (tpl_dir / tpl["html_filename"]).exists(), f"Missing {tpl['html_filename']}"
    assert len(DEFAULT_SETTINGS["templates"]) == 15


def test_unique_svg_arrow_marker_ids():
    svg_bad = render_chessboard_svg("rnbqkbnr/pppppppp/8/8/4P3/8/PPPP1PPP/RNBQKBNR b KQkq - 0 1", size=442, arrow_uci="g8f6", arrow_color=ARROW_MISTAKE)
    svg_good = render_chessboard_svg("rnbqkbnr/pppppppp/8/8/4P3/8/PPPP1PPP/RNBQKBNR b KQkq - 0 1", size=442, arrow_uci="g7g6", arrow_color=ARROW_GOOD)
    assert "arrowHead_E11D48_442" in svg_bad
    assert "arrowHead_16A34A_442" in svg_good


def test_render_t07_and_quality_gate(tmp_path: Path):
    renderer = TemplateImageRenderer()
    qa = QualityGateService()
    brand = DEFAULT_SETTINGS["brand"]

    out_jpg = tmp_path / "test_t07.jpg"
    renderer.render_post_image(
        template_code="T07",
        template_html_name="t07_student_achievements.html",
        payload={
            "title_prefix": "Template Preview:",
            "title_highlight": "Student Spotlight",
            "milestone_badge": "Authorized Milestone Card",
            "description": "Layout preview demonstrating verified student milestone framing and spacing.",
            "coach_note": "Authorized Photo & Consent Required Before Publishing",
            "visual_path": "assets/media_library/child_chess_tip_1.png",
            "footer_text": "BUILD BETTER THINKERS, ONE MOVE AT A TIME.",
        },
        brand_cfg=brand,
        output_path=out_jpg,
    )
    assert out_jpg.exists()
    with Image.open(out_jpg) as im:
        assert im.size == (1080, 1350)
        assert im.format == "JPEG"

    report = qa.evaluate(
        image_path=out_jpg,
        category="student_achievements",
        template_code="T07",
        headline="Template Preview: Student Spotlight",
        subheadline="Milestone preview",
        cta_text="Book a Free Trial Class",
        full_caption="🏆 Celebrating student dedication at Morphy Chess Academy! Book a Free Trial Class at morphychessacademy.com! #MorphyChessAcademy #StudentSpotlight #ChessForKids #LearnChess",
        hashtags=["#MorphyChessAcademy", "#StudentSpotlight", "#ChessForKids", "#LearnChess"],
        brand_cfg=brand,
        chess_verified=True,
    )
    assert report.passed is True
    assert report.score == 100


def test_quality_gate_blocks_fabricated_promo_and_iq_claims(tmp_path: Path):
    qa = QualityGateService()
    brand = DEFAULT_SETTINGS["brand"]
    sample = tmp_path / "promo_bad.jpg"
    im = Image.new("RGB", (1080, 1350), (255, 255, 255))
    for x in range(50, 300):
        for y in range(40, 100):
            im.putpixel((x, y), (26, 54, 93))
        for y in range(150, 260):
            im.putpixel((x, y), (245, 166, 35))
    im.save(sample, format="JPEG")

    report = qa.evaluate(
        image_path=sample,
        category="learning_journey",
        template_code="T15",
        headline="50% off discount this week only!",
        subheadline="Limited time only offer ends tonight",
        cta_text="Book a Free Trial Class",
        full_caption="Grab our 50% off discount now at morphychessacademy.com! #MorphyChessAcademy #Chess #Kids #Trial",
        hashtags=["#MorphyChessAcademy", "#Chess", "#Kids", "#Trial"],
        brand_cfg=brand,
        chess_verified=True,
    )
    assert report.passed is False
    assert report.checks["proper_cta"]["passed"] is False
