"""Configuration for GitHub Actions & local CLI runs (zero server/DB dependencies)."""

from __future__ import annotations

import os
import shutil
from functools import lru_cache
from pathlib import Path
from typing import Optional

from pydantic_settings import BaseSettings, SettingsConfigDict

BACKEND_DIR = Path(__file__).resolve().parent.parent
PROJECT_ROOT = BACKEND_DIR.parent


class Settings(BaseSettings):
    """Runtime settings loaded from environment variables, GitHub Secrets, or .env."""

    model_config = SettingsConfigDict(
        env_file=(str(PROJECT_ROOT / ".env"), str(BACKEND_DIR / ".env")),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # AI Content Generation (Gemini Free Tier)
    gemini_api_key: str = ""
    gemini_text_model: str = "gemini-2.5-flash"

    # Official Instagram Graph API
    ig_api_mode: str = "instagram_login"  # instagram_login | facebook_login
    ig_graph_version: str = "v22.0"
    ig_user_id: str = ""
    ig_access_token: str = ""

    # Public HTTPS Image Hosting
    image_host_mode: str = "auto"  # auto | github_raw | github_pages | cloudinary
    github_repository: str = ""
    github_branch: str = "main"
    image_public_base_url: str = ""

    # Optional Cloudinary Free Tier (for private repositories)
    cloudinary_cloud_name: str = ""
    cloudinary_api_key: str = ""
    cloudinary_api_secret: str = ""

    # Runtime executables
    stockfish_path: str = ""
    browser_executable_path: str = ""

    # Safety switch: default false so dry runs never accidentally post
    publish_enabled: bool = False

    @property
    def project_root(self) -> Path:
        return PROJECT_ROOT

    @property
    def backend_dir(self) -> Path:
        return BACKEND_DIR

    @property
    def assets_dir(self) -> Path:
        return PROJECT_ROOT / "assets"

    @property
    def templates_dir(self) -> Path:
        return self.assets_dir / "templates"

    @property
    def data_dir(self) -> Path:
        path = PROJECT_ROOT / "data"
        path.mkdir(parents=True, exist_ok=True)
        return path

    @property
    def generated_posts_dir(self) -> Path:
        path = PROJECT_ROOT / "generated" / "posts"
        path.mkdir(parents=True, exist_ok=True)
        return path

    @property
    def logo_file_path(self) -> Path:
        mirrored = self.assets_dir / "brand" / "logo.png"
        if mirrored.exists():
            return mirrored
        return PROJECT_ROOT / "logo.png"

    def resolve_stockfish_path(self) -> Optional[str]:
        candidates = [
            self.stockfish_path,
            str(BACKEND_DIR / "bin" / "stockfish.exe"),
            str(BACKEND_DIR / "bin" / "stockfish"),
            shutil.which("stockfish") or "",
            "/usr/games/stockfish",
            "/usr/bin/stockfish",
            "/usr/local/bin/stockfish",
        ]
        for c in candidates:
            if c and Path(c).is_file():
                return str(Path(c).resolve())
        return None

    def resolve_browser_executable(self) -> Optional[str]:
        candidates = [
            self.browser_executable_path,
            os.environ.get("PLAYWRIGHT_CHROMIUM_EXECUTABLE_PATH", ""),
            r"C:\Program Files\Google\Chrome\Application\chrome.exe",
            r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
            r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
            r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
            "/usr/bin/chromium",
            "/usr/bin/chromium-browser",
            "/usr/bin/google-chrome",
        ]
        for c in candidates:
            if c and Path(c).is_file():
                return str(Path(c))
        return None


@lru_cache
def get_settings() -> Settings:
    return Settings()
