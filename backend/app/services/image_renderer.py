"""Playwright HTML/CSS/SVG template renderer producing 1080x1350 branded Instagram JPEGs across all 15 templates."""

from __future__ import annotations

import asyncio
import concurrent.futures
from pathlib import Path
from typing import Any, Dict

from jinja2 import Environment, FileSystemLoader, select_autoescape
from PIL import Image
from playwright.sync_api import sync_playwright

from app.config import get_settings
from app.services.svg_board import (
    ARROW_GOOD,
    ARROW_MISTAKE,
    HIGHLIGHT_GOOD,
    HIGHLIGHT_MISTAKE,
    render_chessboard_svg,
)


class ImageRenderError(RuntimeError):
    """Raised when HTML-to-image rendering fails."""


class TemplateImageRenderer:
    """Renders all 15 Morphy HTML/SVG templates to 1080x1350 sRGB JPEGs."""

    def __init__(self) -> None:
        self.settings = get_settings()
        self.templates_dir = self.settings.templates_dir
        self.env = Environment(
            loader=FileSystemLoader(str(self.templates_dir)),
            autoescape=select_autoescape(["html", "xml"]),
        )

    def _resolve_asset_uri(self, rel_or_abs_path: str) -> str:
        p = Path(rel_or_abs_path)
        if not p.is_absolute():
            candidates = [
                self.settings.project_root / rel_or_abs_path,
                self.settings.assets_dir / rel_or_abs_path,
                self.settings.backend_dir / rel_or_abs_path,
            ]
            p = next((c for c in candidates if c.exists()), candidates[0])
        if not p.exists():
            raise ImageRenderError(f"Required visual asset not found: {p}")
        return p.resolve().as_uri()

    def _build_context(
        self,
        template_code: str,
        payload: Dict[str, Any],
        brand_cfg: Dict[str, Any],
    ) -> Dict[str, Any]:
        fonts_css = (self.settings.assets_dir / "fonts" / "fonts.css").resolve()
        base_css = (self.templates_dir / "base.css").resolve()
        logo_path = self.settings.logo_file_path
        if not logo_path.exists():
            raise ImageRenderError(f"Official brand logo missing at {logo_path}")

        ctx: Dict[str, Any] = {
            "fonts_css_uri": fonts_css.as_uri() if fonts_css.exists() else "",
            "base_css_uri": base_css.as_uri(),
            "logo_uri": logo_path.resolve().as_uri(),
            "brand_name": brand_cfg.get("brand_name", "Morphy Chess Academy"),
            "website_url": brand_cfg.get("website_url", "https://www.morphychessacademy.com/"),
            "tagline_top": brand_cfg.get("tagline_top", "Think • Plan • Move"),
            "footer_text": payload.get("footer_text") or brand_cfg.get("tagline_footer", "BUILD BETTER THINKERS, ONE MOVE AT A TIME."),
        }

        if template_code == "T01":
            fen = payload["fen"]
            side = payload.get("side_to_move", "White")
            ori = payload.get("board_orientation") or ("black" if side.lower() == "black" else "white")
            ctx.update(
                {
                    "side_to_move": side,
                    "difficulty": payload.get("difficulty", "Medium"),
                    "theme": payload.get("theme", "Tactic"),
                    "answer_prompt": payload.get("answer_prompt", "Solution & explanation in caption!"),
                    "hook_prefix": payload.get("hook_prefix", "Can you find the"),
                    "hook_highlight": payload.get("hook_highlight", "winning move?"),
                    "footer_text": payload.get("footer_text", "FOLLOW FOR DAILY CHESS PUZZLES"),
                    "board_svg": render_chessboard_svg(fen=fen, size=675, orientation=ori),
                }
            )
        elif template_code == "T02":
            visual_path = payload.get("visual_path") or "assets/media_library/studio_black_king.png"
            quote_len = len(
                f"{payload.get('quote_before', '')} {payload.get('quote_highlight', '')} {payload.get('quote_after', '')}".strip()
            )
            ctx.update(
                {
                    "quote_before": payload.get("quote_before", ""),
                    "quote_highlight": payload.get("quote_highlight", ""),
                    "quote_after": payload.get("quote_after", ""),
                    "quote_font_size": 50 if quote_len > 90 else (56 if quote_len > 65 else 62),
                    "attribution": payload.get("attribution", "Morphy Chess Academy"),
                    "quote_reflection": payload.get("quote_reflection") or payload.get("message", ""),
                    "cta_text": payload.get("cta_text", "Join Morphy Chess Academy"),
                    "visual_uri": self._resolve_asset_uri(visual_path),
                    "footer_text": payload.get("footer_text", "BUILD BETTER THINKERS, ONE MOVE AT A TIME."),
                }
            )
        elif template_code == "T03":
            visual_path = payload.get("visual_path") or "assets/media_library/child_tip_girl_cutout.png"
            ctx.update(
                {
                    "title_prefix": payload.get("title_prefix", "Control the"),
                    "title_highlight": payload.get("title_highlight", "Centre!"),
                    "subtitle": payload.get("subtitle", ""),
                    "quick_tips": payload.get("quick_tips", []),
                    "takeaway_prefix": payload.get("takeaway_prefix", "Strong habits build a"),
                    "takeaway_highlight": payload.get("takeaway_highlight", "stronger game!"),
                    "visual_uri": self._resolve_asset_uri(visual_path),
                    "footer_text": payload.get("footer_text", "FOLLOW FOR MORE CHESS TIPS"),
                }
            )
        elif template_code == "T04":
            visual_path = payload.get("visual_path") or "assets/media_library/studio_white_knight.png"
            fen = payload.get("fen")
            board_svg = render_chessboard_svg(fen=fen, size=415) if fen else None
            ctx.update(
                {
                    "title_prefix": payload.get("title_prefix", "Chess Began in"),
                    "title_highlight": payload.get("title_highlight", "Ancient India!"),
                    "fact_topic": payload.get("fact_topic", "Chess History"),
                    "fact_body": payload.get("fact_body", ""),
                    "key_points": payload.get("key_points", []),
                    "takeaway_prefix": payload.get("takeaway_prefix", "Every game connects us to"),
                    "takeaway_highlight": payload.get("takeaway_highlight", "centuries of strategy!"),
                    "board_svg": board_svg,
                    "visual_uri": self._resolve_asset_uri(visual_path) if not board_svg else "",
                    "footer_text": payload.get("footer_text", "FOLLOW FOR MORE CHESS FACTS"),
                }
            )
        elif template_code == "T05":
            fen = payload["fen"]
            hl = {sq: HIGHLIGHT_GOOD for sq in payload.get("highlight_squares", [])}
            ctx.update(
                {
                    "title_prefix": payload.get("title_prefix", "How Pieces"),
                    "title_highlight": payload.get("title_highlight", "Work Together!"),
                    "subtitle": payload.get("subtitle", ""),
                    "board_svg": render_chessboard_svg(
                        fen=fen,
                        size=458,
                        highlight_squares=hl or None,
                        arrow_uci=payload.get("arrow_uci"),
                        arrow_color=ARROW_GOOD,
                    ),
                    "board_caption": payload.get("board_caption", "Verified Chess Diagram"),
                    "steps": payload.get("steps", []),
                    "takeaway_prefix": payload.get("takeaway_prefix", "Practice this habit in"),
                    "takeaway_highlight": payload.get("takeaway_highlight", "your next game!"),
                    "footer_text": payload.get("footer_text", "FOLLOW FOR CHESS LESSONS"),
                }
            )
        elif template_code == "T06":
            fen = payload["fen"]
            side = payload.get("side_to_move", "White")
            ori = "black" if side.lower() == "black" else "white"
            mistake_uci = payload.get("mistake_move_uci", "")
            best_uci = payload.get("best_move_uci", "")
            m_hl = {mistake_uci[0:2]: HIGHLIGHT_MISTAKE, mistake_uci[2:4]: HIGHLIGHT_MISTAKE} if len(mistake_uci) >= 4 else {}
            b_hl = {best_uci[0:2]: HIGHLIGHT_GOOD, best_uci[2:4]: HIGHLIGHT_GOOD} if len(best_uci) >= 4 else {}
            ctx.update(
                {
                    "subtitle": payload.get("subtitle", ""),
                    "side_to_move": side,
                    "mistake_move_san": payload.get("mistake_move_san", "Mistake"),
                    "best_move_san": payload.get("best_move_san", "Best Move"),
                    "mistake_note": payload.get("mistake_note", ""),
                    "best_note": payload.get("best_note", ""),
                    "mistake_board_svg": render_chessboard_svg(
                        fen=fen, size=442, orientation=ori, highlight_squares=m_hl, arrow_uci=mistake_uci, arrow_color=ARROW_MISTAKE
                    ),
                    "best_board_svg": render_chessboard_svg(
                        fen=fen, size=442, orientation=ori, highlight_squares=b_hl, arrow_uci=best_uci, arrow_color=ARROW_GOOD
                    ),
                    "takeaway_prefix": payload.get("takeaway_prefix", "Pause and check threats"),
                    "takeaway_highlight": payload.get("takeaway_highlight", "before you move!"),
                    "footer_text": payload.get("footer_text", "FOLLOW FOR MORE CHESS TIPS"),
                }
            )
        elif template_code == "T07":
            visual_path = payload.get("visual_path")
            if not visual_path:
                raise ImageRenderError("Template T07 requires an authorized student photograph.")
            ctx.update(
                {
                    "title_prefix": payload.get("title_prefix", "Congratulations,"),
                    "title_highlight": payload.get("title_highlight", "Champion!"),
                    "milestone_badge": payload.get("milestone_badge", "Academy Milestone"),
                    "description": payload.get("description", ""),
                    "coach_note": payload.get("coach_note", ""),
                    "takeaway_prefix": payload.get("takeaway_prefix", "Proudly training at"),
                    "takeaway_highlight": payload.get("takeaway_highlight", "Morphy Chess Academy!"),
                    "visual_uri": self._resolve_asset_uri(visual_path),
                    "footer_text": payload.get("footer_text", "BUILD BETTER THINKERS, ONE MOVE AT A TIME."),
                }
            )
        elif template_code == "T08":
            fen = payload["fen"]
            hl = {sq: HIGHLIGHT_GOOD for sq in payload.get("highlight_squares", ["e4", "d4", "e5", "d5"])}
            ctx.update(
                {
                    "title_prefix": payload.get("title_prefix", "Master the"),
                    "title_highlight": payload.get("title_highlight", "Italian Game!"),
                    "opening_moves": payload.get("opening_moves", "1. e4 e5 2. Nf3 Nc6 3. Bc4"),
                    "board_svg": render_chessboard_svg(
                        fen=fen, size=465, highlight_squares=hl, arrow_uci=payload.get("arrow_uci"), arrow_color=ARROW_GOOD
                    ),
                    "main_goal": payload.get("main_goal", ""),
                    "watch_out": payload.get("watch_out", ""),
                    "principles": payload.get("principles", []),
                    "footer_text": payload.get("footer_text", "FOLLOW FOR OPENING STRATEGY"),
                }
            )
        elif template_code == "T09":
            fen = payload["fen"]
            side = payload.get("side_to_move", "White")
            ori = payload.get("board_orientation") or ("black" if side.lower() == "black" else "white")
            ctx.update(
                {
                    "theme": payload.get("theme", "Fork / Pin"),
                    "headline": payload.get("headline", "Spot the Winning Tactic!"),
                    "side_to_move": side,
                    "difficulty": payload.get("difficulty", "Medium"),
                    "board_svg": render_chessboard_svg(fen=fen, size=670, orientation=ori),
                    "puzzle_question": payload.get("puzzle_question", f"Find the best tactical shot for {side}!"),
                    "solution_teaser": payload.get("solution_teaser", "Solution & full line in caption ↓"),
                    "footer_text": payload.get("footer_text", "FOLLOW FOR DAILY CHESS TACTICS"),
                }
            )
        elif template_code == "T10":
            visual_path = payload.get("visual_path") or "assets/media_library/child_thinking_cutout.png"
            ctx.update(
                {
                    "myth_statement": payload.get("myth_statement", ""),
                    "myth_reason": payload.get("myth_reason", ""),
                    "fact_statement": payload.get("fact_statement", ""),
                    "fact_reason": payload.get("fact_reason", ""),
                    "fact_badge": payload.get("fact_badge", "Verified Chess Principle"),
                    "takeaway_prefix": payload.get("takeaway_prefix", "Smart chess starts with"),
                    "takeaway_highlight": payload.get("takeaway_highlight", "smart fundamentals!"),
                    "visual_uri": self._resolve_asset_uri(visual_path),
                    "footer_text": payload.get("footer_text", "FOLLOW FOR SMART CHESS TRUTHS"),
                }
            )
        elif template_code == "T11":
            fen = payload["fen"]
            side = payload.get("side_to_move", "White")
            ori = "black" if side.lower() == "black" else "white"
            hl = {sq: HIGHLIGHT_GOOD for sq in payload.get("highlight_squares", [])}
            ctx.update(
                {
                    "part_of_speech": payload.get("part_of_speech", "Tactical Motif"),
                    "term": payload.get("term", "Knight Fork"),
                    "definition": payload.get("definition", ""),
                    "board_svg": render_chessboard_svg(
                        fen=fen, size=452, orientation=ori, highlight_squares=hl or None, arrow_uci=payload.get("arrow_uci"), arrow_color=ARROW_GOOD
                    ),
                    "example_label": payload.get("example_label", "Example Position"),
                    "spot_tips": payload.get("spot_tips", []),
                    "takeaway_prefix": payload.get("takeaway_prefix", "Save this term to build"),
                    "takeaway_highlight": payload.get("takeaway_highlight", "your chess vocabulary!"),
                    "footer_text": payload.get("footer_text", "FOLLOW FOR CHESS VOCABULARY"),
                }
            )
        elif template_code == "T12":
            fen = payload["fen"]
            side = payload.get("side_to_move", "White")
            ori = "black" if side.lower() == "black" else "white"
            hl = {sq: HIGHLIGHT_GOOD for sq in payload.get("highlight_squares", [])}
            ctx.update(
                {
                    "concept_tag": payload.get("concept_tag", "King & Pawn"),
                    "title_prefix": payload.get("title_prefix", "Master King"),
                    "title_highlight": payload.get("title_highlight", "Opposition!"),
                    "board_svg": render_chessboard_svg(
                        fen=fen, size=515, orientation=ori, highlight_squares=hl or None, arrow_uci=payload.get("arrow_uci"), arrow_color=ARROW_GOOD
                    ),
                    "position_caption": payload.get("position_caption", ""),
                    "golden_rule": payload.get("golden_rule", ""),
                    "plan_steps": payload.get("plan_steps", []),
                    "takeaway_prefix": payload.get("takeaway_prefix", "Endgames turn"),
                    "takeaway_highlight": payload.get("takeaway_highlight", "good players into champions!"),
                    "footer_text": payload.get("footer_text", "FOLLOW FOR ENDGAME LESSONS"),
                }
            )
        elif template_code == "T13":
            visual_path = payload.get("visual_path") or "assets/media_library/child_chess_tip_2.png"
            ctx.update(
                {
                    "title_prefix": payload.get("title_prefix", "Why Chess Helps"),
                    "title_highlight": payload.get("title_highlight", "Kids Thrive!"),
                    "subtitle": payload.get("subtitle", ""),
                    "photo_caption": payload.get("photo_caption", "Interactive Coaching • Ages 5–15"),
                    "skills": payload.get("skills", []),
                    "cta_text": payload.get("cta_text", "Book a Free Trial Class"),
                    "visual_uri": self._resolve_asset_uri(visual_path),
                    "footer_text": payload.get("footer_text", "BUILD BETTER THINKERS, ONE MOVE AT A TIME."),
                }
            )
        elif template_code == "T14":
            fen = payload["fen"]
            side = payload.get("side_to_move", "White")
            ori = "black" if side.lower() == "black" else "white"
            ctx.update(
                {
                    "challenge_type": payload.get("challenge_type", "Mate in 1 Challenge"),
                    "title_prefix": payload.get("title_prefix", "Can You"),
                    "title_highlight": payload.get("title_highlight", "Spot the Win?"),
                    "side_to_move": side,
                    "board_svg": render_chessboard_svg(fen=fen, size=630, orientation=ori),
                    "options": payload.get("options", []),
                    "footer_text": payload.get("footer_text", "FOLLOW FOR DAILY CHESS CHALLENGES"),
                }
            )
        elif template_code == "T15":
            ctx.update(
                {
                    "title_prefix": payload.get("title_prefix", "Your Child's"),
                    "title_highlight": payload.get("title_highlight", "Chess Journey!"),
                    "subtitle": payload.get("subtitle", ""),
                    "stages": payload.get("stages", []),
                    "cta_text": payload.get("cta_text", "Book a Free Trial Class"),
                    "footer_text": payload.get("footer_text", "BUILD BETTER THINKERS, ONE MOVE AT A TIME."),
                }
            )
        return ctx

    def _render_sync(self, html_content: str, output_jpg_path: Path, width: int, height: int) -> None:
        output_jpg_path.parent.mkdir(parents=True, exist_ok=True)
        temp_html = output_jpg_path.with_suffix(".render.html")
        temp_png = output_jpg_path.with_suffix(".raw.png")
        temp_html.write_text(html_content, encoding="utf-8")
        try:
            exe_path = self.settings.resolve_browser_executable()
            with sync_playwright() as pw:
                launch_kwargs: Dict[str, Any] = {"headless": True}
                if exe_path:
                    launch_kwargs["executable_path"] = exe_path
                try:
                    browser = pw.chromium.launch(**launch_kwargs)
                except Exception:
                    browser = pw.chromium.launch(headless=True)
                try:
                    page = browser.new_page(viewport={"width": width, "height": height}, device_scale_factor=1)
                    page.goto(temp_html.resolve().as_uri(), wait_until="load")
                    page.evaluate("() => document.fonts ? document.fonts.ready : Promise.resolve()")
                    page.screenshot(path=str(temp_png), type="png", full_page=False)
                finally:
                    browser.close()

            with Image.open(temp_png) as im:
                rgb = im.convert("RGB")
                rgb.save(output_jpg_path, format="JPEG", quality=95, subsampling=0, optimize=True)
        finally:
            for tmp in (temp_html, temp_png):
                if tmp.exists():
                    try:
                        tmp.unlink()
                    except Exception:
                        pass

    def render_post_image(
        self,
        template_code: str,
        template_html_name: str,
        payload: Dict[str, Any],
        brand_cfg: Dict[str, Any],
        output_path: Path,
        width: int = 1080,
        height: int = 1350,
    ) -> Path:
        """Render template HTML to a 1080x1350 sRGB JPEG compatible with Instagram Graph API."""
        template = self.env.get_template(template_html_name)
        ctx = self._build_context(template_code, payload, brand_cfg)
        html_content = template.render(**ctx)

        try:
            asyncio.get_running_loop()
            in_loop = True
        except RuntimeError:
            in_loop = False

        if in_loop:
            with concurrent.futures.ThreadPoolExecutor(max_workers=1) as pool:
                fut = pool.submit(self._render_sync, html_content, output_path, width, height)
                fut.result(timeout=60)
        else:
            self._render_sync(html_content, output_path, width, height)

        if not output_path.exists():
            raise ImageRenderError(f"Playwright finished without creating {output_path}")
        return output_path
