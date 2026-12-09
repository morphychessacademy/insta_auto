"""Git-committed JSON data persistence & public HTTPS image URL resolution."""

from __future__ import annotations

import hashlib
import json
import os
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

import httpx

from app.config import get_settings

DEFAULT_SETTINGS: Dict[str, Any] = {
    "brand": {
        "brand_name": "Morphy Chess Academy",
        "website_url": "https://www.morphychessacademy.com/",
        "instagram_handle": "@morphychessacademy",
        "primary_navy": "#1A365D",
        "secondary_blue": "#2C5282",
        "accent_gold": "#F5A623",
        "warm_yellow": "#FFE58A",
        "light_bg": "#E2E8F0",
        "main_bg": "#FFFFFF",
        "heading_font": "Plus Jakarta Sans",
        "body_font": "Inter",
        "tagline_top": "Think • Plan • Move",
        "tagline_footer": "BUILD BETTER THINKERS, ONE MOVE AT A TIME.",
    },
    "automation": {
        "enabled": True,
        "publish_mode_default": False,
        "timezone": "Asia/Kolkata",
        "posting_time_ist": "18:00",
        "cron_utc": "30 12 * * *",
        "topic_cooldown_days": 7,
        "max_publish_retries": 3,
        "category_weights": {
            "whats_your_move": 14,
            "chess_quotes": 8,
            "chess_tips": 12,
            "chess_facts": 8,
            "chess_learning": 8,
            "chess_mistakes": 10,
            "opening_strategy": 7,
            "tactical_puzzle": 8,
            "myth_vs_fact": 5,
            "chess_vocabulary": 5,
            "endgame_masterclass": 5,
            "parent_education": 4,
            "chess_challenge": 4,
            "learning_journey": 2,
        },
    },
    "templates": [
        {
            "code": "T01",
            "name": "What's Your Move? / Chess Puzzle",
            "category": "whats_your_move",
            "html_filename": "t01_whats_your_move.html",
            "default_cta": "Can you find the winning move?",
            "default_footer": "FOLLOW FOR DAILY CHESS PUZZLES",
            "dimensions": "1080x1350",
        },
        {
            "code": "T02",
            "name": "Chess Quotes",
            "category": "chess_quotes",
            "html_filename": "t02_chess_quotes.html",
            "default_cta": "Join Morphy Chess Academy",
            "default_footer": "BUILD BETTER THINKERS, ONE MOVE AT A TIME.",
            "dimensions": "1080x1350",
        },
        {
            "code": "T03",
            "name": "Chess Tips",
            "category": "chess_tips",
            "html_filename": "t03_chess_tips.html",
            "default_cta": "Book a Free Trial Class",
            "default_footer": "FOLLOW FOR MORE CHESS TIPS",
            "dimensions": "1080x1350",
        },
        {
            "code": "T04",
            "name": "Chess Facts",
            "category": "chess_facts",
            "html_filename": "t04_chess_facts.html",
            "default_cta": "Did you know?",
            "default_footer": "FOLLOW FOR MORE CHESS FACTS",
            "dimensions": "1080x1350",
        },
        {
            "code": "T05",
            "name": "Chess Learning / Educational",
            "category": "chess_learning",
            "html_filename": "t05_chess_learning.html",
            "default_cta": "Learn step by step!",
            "default_footer": "FOLLOW FOR CHESS LESSONS",
            "dimensions": "1080x1350",
        },
        {
            "code": "T06",
            "name": "Chess Mistake Comparison",
            "category": "chess_mistakes",
            "html_filename": "t06_chess_mistakes.html",
            "default_cta": "Pause and check threats before you move!",
            "default_footer": "FOLLOW FOR MORE CHESS TIPS",
            "dimensions": "1080x1350",
        },
        {
            "code": "T07",
            "name": "Student Achievements",
            "category": "student_achievements",
            "html_filename": "t07_student_achievements.html",
            "default_cta": "Proudly training at Morphy Chess Academy!",
            "default_footer": "BUILD BETTER THINKERS, ONE MOVE AT A TIME.",
            "dimensions": "1080x1350",
        },
        {
            "code": "T08",
            "name": "Opening Strategy",
            "category": "opening_strategy",
            "html_filename": "t08_opening_strategy.html",
            "default_cta": "Master opening principles step by step!",
            "default_footer": "FOLLOW FOR OPENING STRATEGY",
            "dimensions": "1080x1350",
        },
        {
            "code": "T09",
            "name": "Tactical Puzzle",
            "category": "tactical_puzzle",
            "html_filename": "t09_tactical_puzzle.html",
            "default_cta": "Comment the winning tactical move!",
            "default_footer": "FOLLOW FOR DAILY CHESS TACTICS",
            "dimensions": "1080x1350",
        },
        {
            "code": "T10",
            "name": "Chess Myth vs Fact",
            "category": "myth_vs_fact",
            "html_filename": "t10_myth_vs_fact.html",
            "default_cta": "Know the truth behind the 64 squares!",
            "default_footer": "FOLLOW FOR SMART CHESS TRUTHS",
            "dimensions": "1080x1350",
        },
        {
            "code": "T11",
            "name": "Chess Vocabulary",
            "category": "chess_vocabulary",
            "html_filename": "t11_chess_vocabulary.html",
            "default_cta": "Save this chess term to build your vocabulary!",
            "default_footer": "FOLLOW FOR CHESS VOCABULARY",
            "dimensions": "1080x1350",
        },
        {
            "code": "T12",
            "name": "Endgame Masterclass",
            "category": "endgame_masterclass",
            "html_filename": "t12_endgame_masterclass.html",
            "default_cta": "Master endgames to win more close games!",
            "default_footer": "FOLLOW FOR ENDGAME LESSONS",
            "dimensions": "1080x1350",
        },
        {
            "code": "T13",
            "name": "Parent Education",
            "category": "parent_education",
            "html_filename": "t13_parent_education.html",
            "default_cta": "Book a Free Trial Class",
            "default_footer": "BUILD BETTER THINKERS, ONE MOVE AT A TIME.",
            "dimensions": "1080x1350",
        },
        {
            "code": "T14",
            "name": "Chess Challenge",
            "category": "chess_challenge",
            "html_filename": "t14_chess_challenge.html",
            "default_cta": "Comment A, B, or C below!",
            "default_footer": "FOLLOW FOR DAILY CHESS CHALLENGES",
            "dimensions": "1080x1350",
        },
        {
            "code": "T15",
            "name": "Academy / Learning Journey",
            "category": "learning_journey",
            "html_filename": "t15_learning_journey.html",
            "default_cta": "Book a Free Trial Class",
            "default_footer": "BUILD BETTER THINKERS, ONE MOVE AT A TIME.",
            "dimensions": "1080x1350",
        },
    ],
    "authorized_student_achievements": [],
}

DEFAULT_PUBLISHING_STATE: Dict[str, Any] = {
    "last_run_utc": None,
    "last_run_ist": None,
    "last_generated_date_ist": None,
    "last_generated_post_uid": None,
    "last_published_post_uid": None,
    "last_published_at_utc": None,
    "last_status": "idle",
    "consecutive_failures": 0,
    "pending_publish_uids": [],
    "token_status": "unverified",
    "last_error": None,
}


class JsonStorageService:
    """Manages repository-backed JSON state files and public HTTPS image URLs."""

    def __init__(self, data_dir: Optional[Path] = None) -> None:
        self.settings = get_settings()
        self.data_dir = data_dir or self.settings.data_dir
        self.data_dir.mkdir(parents=True, exist_ok=True)
        self.ensure_initialized()

    def _path(self, filename: str) -> Path:
        return self.data_dir / filename

    @staticmethod
    def read_json(path: Path, default: Any) -> Any:
        if not path.exists():
            return default
        raw = path.read_text(encoding="utf-8").strip()
        if not raw:
            return default
        return json.loads(raw)

    @staticmethod
    def write_json_atomic(path: Path, payload: Any) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        tmp = path.with_suffix(path.suffix + ".tmp")
        tmp.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        os.replace(tmp, path)

    def ensure_initialized(self) -> None:
        defaults: Dict[str, Any] = {
            "settings.json": DEFAULT_SETTINGS,
            "content_history.json": {"posts": []},
            "post_history.json": {"publications": []},
            "publishing_state.json": DEFAULT_PUBLISHING_STATE,
            "analytics_history.json": {"last_synced_utc": None, "records": [], "category_totals": {}},
            "logs.json": {"entries": []},
        }
        for fname, default_val in defaults.items():
            p = self._path(fname)
            if not p.exists():
                self.write_json_atomic(p, default_val)

    def get_settings_data(self) -> Dict[str, Any]:
        data = self.read_json(self._path("settings.json"), DEFAULT_SETTINGS)
        # Ensure newly added templates (T08-T15) exist even on existing settings.json
        existing_codes = {t["code"] for t in data.get("templates", [])}
        if len(existing_codes) < len(DEFAULT_SETTINGS["templates"]):
            data["templates"] = DEFAULT_SETTINGS["templates"]
        return data

    def get_content_history(self) -> Dict[str, Any]:
        return self.read_json(self._path("content_history.json"), {"posts": []})

    def save_content_history(self, data: Dict[str, Any]) -> None:
        self.write_json_atomic(self._path("content_history.json"), data)

    def get_post_history(self) -> Dict[str, Any]:
        return self.read_json(self._path("post_history.json"), {"publications": []})

    def save_post_history(self, data: Dict[str, Any]) -> None:
        self.write_json_atomic(self._path("post_history.json"), data)

    def get_publishing_state(self) -> Dict[str, Any]:
        return self.read_json(self._path("publishing_state.json"), dict(DEFAULT_PUBLISHING_STATE))

    def save_publishing_state(self, state: Dict[str, Any]) -> None:
        self.write_json_atomic(self._path("publishing_state.json"), state)

    def get_analytics_history(self) -> Dict[str, Any]:
        return self.read_json(
            self._path("analytics_history.json"), {"last_synced_utc": None, "records": [], "category_totals": {}}
        )

    def save_analytics_history(self, data: Dict[str, Any]) -> None:
        self.write_json_atomic(self._path("analytics_history.json"), data)

    def append_log(
        self,
        level: str,
        stage: str,
        message: str,
        post_uid: Optional[str] = None,
        details: Optional[Dict[str, Any]] = None,
    ) -> None:
        logs = self.read_json(self._path("logs.json"), {"entries": []})
        entries: List[Dict[str, Any]] = logs.get("entries", [])
        entries.insert(
            0,
            {
                "timestamp_utc": datetime.now(timezone.utc).isoformat(),
                "level": level,
                "stage": stage,
                "post_uid": post_uid,
                "message": message,
                "details": details or {},
            },
        )
        logs["entries"] = entries[:250]
        self.write_json_atomic(self._path("logs.json"), logs)

    def _upload_cloudinary(self, image_path: Path, public_id: str) -> str:
        cloud = self.settings.cloudinary_cloud_name.strip()
        api_key = self.settings.cloudinary_api_key.strip()
        api_secret = self.settings.cloudinary_api_secret.strip()
        if not (cloud and api_key and api_secret):
            raise RuntimeError("Cloudinary credentials incomplete.")

        timestamp = int(time.time())
        folder = "morphy_chess_posts"
        to_sign = f"folder={folder}&public_id={public_id}&timestamp={timestamp}{api_secret}"
        signature = hashlib.sha1(to_sign.encode("utf-8")).hexdigest()

        with image_path.open("rb") as fh:
            resp = httpx.post(
                f"https://api.cloudinary.com/v1_1/{cloud}/image/upload",
                data={
                    "api_key": api_key,
                    "timestamp": str(timestamp),
                    "folder": folder,
                    "public_id": public_id,
                    "signature": signature,
                },
                files={"file": (image_path.name, fh, "image/jpeg")},
                timeout=30.0,
            )
        if resp.status_code >= 400:
            raise RuntimeError(f"Cloudinary upload failed ({resp.status_code}): {resp.text}")
        secure_url = resp.json().get("secure_url")
        if not secure_url:
            raise RuntimeError("Cloudinary upload returned no secure_url.")
        return secure_url

    def resolve_public_image_url(self, rel_repo_path: str, local_image_path: Path, post_uid: str) -> Dict[str, str]:
        mode = self.settings.image_host_mode.lower().strip()
        clean_rel = rel_repo_path.replace("\\", "/").lstrip("/")

        has_cloudinary = bool(
            self.settings.cloudinary_cloud_name.strip()
            and self.settings.cloudinary_api_key.strip()
            and self.settings.cloudinary_api_secret.strip()
        )
        if mode == "cloudinary" or (mode == "auto" and has_cloudinary):
            url = self._upload_cloudinary(local_image_path, post_uid)
            return {"host_mode": "cloudinary", "public_url": url}

        if mode == "github_pages" or (mode == "auto" and self.settings.image_public_base_url.strip()):
            base = self.settings.image_public_base_url.strip().rstrip("/")
            if not base:
                raise RuntimeError("IMAGE_PUBLIC_BASE_URL must be set for github_pages mode.")
            return {"host_mode": "github_pages", "public_url": f"{base}/{clean_rel}"}

        repo = self.settings.github_repository.strip()
        branch = self.settings.github_branch.strip() or "main"
        if not repo or repo == "your-org/insta_chess_automation":
            return {"host_mode": "unconfigured", "public_url": ""}

        raw_url = f"https://raw.githubusercontent.com/{repo}/{branch}/{clean_rel}"
        return {"host_mode": "github_raw", "public_url": raw_url}

    @staticmethod
    def verify_public_url_reachable(url: str, max_wait_seconds: int = 45) -> tuple[bool, str]:
        if not url or not url.startswith("https://"):
            return False, "Public HTTPS image URL is missing or does not start with https://."

        deadline = time.time() + max_wait_seconds
        last_err = "Unreachable"
        while True:
            try:
                with httpx.Client(follow_redirects=True, timeout=15.0) as client:
                    resp = client.get(url, headers={"Range": "bytes=0-1023"})
                    ctype = resp.headers.get("content-type", "").lower()
                    if resp.status_code in (200, 206) and ("image/jpeg" in ctype or "image/jpg" in ctype or "image/" in ctype):
                        return True, f"Verified HTTP {resp.status_code} ({ctype})"
                    last_err = f"HTTP {resp.status_code} ({ctype}). Note: Private GitHub repos return 404 to external crawlers."
            except Exception as exc:
                last_err = str(exc)

            if time.time() >= deadline:
                break
            time.sleep(5)

        return False, last_err
