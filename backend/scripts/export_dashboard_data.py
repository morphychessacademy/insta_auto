"""Export repository data, generated posts, and sample template previews into dashboard/public/ for GitHub Pages."""

from __future__ import annotations

import shutil
import sys
from pathlib import Path

BACKEND_ROOT = Path(__file__).resolve().parent.parent
PROJECT_ROOT = BACKEND_ROOT.parent
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))

from app.services.storage_service import JsonStorageService


def main() -> int:
    storage = JsonStorageService()
    storage.ensure_initialized()

    pub_dir = PROJECT_ROOT / "dashboard" / "public"
    data_dst = pub_dir / "data"
    gen_dst = pub_dir / "generated" / "posts"
    brand_dst = pub_dir / "assets" / "brand"
    previews_dst = pub_dir / "assets" / "template_previews"

    for d in (data_dst, gen_dst, brand_dst, previews_dst):
        d.mkdir(parents=True, exist_ok=True)

    # Copy JSON files
    for json_file in (PROJECT_ROOT / "data").glob("*.json"):
        shutil.copy2(json_file, data_dst / json_file.name)

    # Copy logo
    logo_src = PROJECT_ROOT / "assets" / "brand" / "logo.png"
    if logo_src.exists():
        shutil.copy2(logo_src, brand_dst / "logo.png")

    # Copy generated post JPEGs preserving YYYY-MM subfolders
    gen_src = PROJECT_ROOT / "generated" / "posts"
    if gen_src.exists():
        for img in gen_src.rglob("*.jpg"):
            rel = img.relative_to(gen_src)
            target = gen_dst / rel
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(img, target)

    # Copy template preview images if generated
    prev_src = PROJECT_ROOT / "assets" / "template_previews"
    if prev_src.exists():
        for img in prev_src.glob("*.*"):
            shutil.copy2(img, previews_dst / img.name)

    print(f"Exported dashboard static data to {pub_dir}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
