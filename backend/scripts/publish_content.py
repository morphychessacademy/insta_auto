"""CLI entrypoint: safely publish verified posts to Instagram Graph API and sync Insights."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

BACKEND_ROOT = Path(__file__).resolve().parent.parent
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))

from app.config import get_settings
from app.services.instagram_client import InstagramPublishingService
from app.services.storage_service import JsonStorageService


def main() -> int:
    parser = argparse.ArgumentParser(description="Publish verified post to Instagram Graph API.")
    parser.add_argument("--post-uid", default=None, help="Post UID to publish (defaults to latest pending)")
    parser.add_argument("--publish-enabled", default=None, help="'true' or 'false' (overrides env PUBLISH_ENABLED)")
    parser.add_argument("--dry-run", action="store_true", help="Check readiness & public URL without calling Instagram")
    parser.add_argument("--sync-analytics", action="store_true", help="Sync real Instagram Insights after run")
    parser.add_argument("--sync-analytics-only", action="store_true", help="Only sync Insights without publishing")
    args = parser.parse_args()

    settings = get_settings()
    storage = JsonStorageService()
    ig_svc = InstagramPublishingService(storage=storage)

    if args.sync_analytics_only:
        res = ig_svc.sync_analytics()
        print(json.dumps({"analytics_sync": res}, indent=2))
        return 0

    publish_flag = (
        args.publish_enabled.lower() == "true"
        if args.publish_enabled is not None
        else settings.publish_enabled
    )

    content_history = storage.get_content_history()
    posts = content_history.get("posts", [])
    target = None
    if args.post_uid:
        target = next((p for p in posts if p["post_uid"] == args.post_uid), None)
    else:
        # Pick newest ready_to_publish or retryable failed post that hasn't been published
        target = next(
            (p for p in posts if p.get("status") in {"ready_to_publish", "failed"} and not p.get("ig_media_id")),
            None,
        )

    if not target:
        print(json.dumps({"published": False, "message": "No unpublished post available."}))
        if args.sync_analytics:
            ig_svc.sync_analytics()
        return 0

    uid = target["post_uid"]
    if args.dry_run or not publish_flag:
        local_img = settings.project_root / target["image_repo_path"]
        url_info = storage.resolve_public_image_url(target["image_repo_path"], local_img, uid)
        print(
            json.dumps(
                {
                    "mode": "test_only_dry_run",
                    "post_uid": uid,
                    "headline": target["headline"],
                    "quality_passed": target.get("quality_report", {}).get("passed"),
                    "has_instagram_credentials": ig_svc.has_credentials,
                    "resolved_image_url": url_info,
                    "note": "Publishing skipped because publish_mode is false / dry_run is enabled.",
                },
                indent=2,
            )
        )
        return 0

    result = ig_svc.publish_post(uid)
    if args.sync_analytics:
        result["analytics_sync"] = ig_svc.sync_analytics()

    print(json.dumps(result, indent=2))
    # Do not hard-fail CI if Instagram credentials are simply missing in an unconfigured repo;
    # fail CI only on unexpected API errors when credentials ARE configured.
    if result.get("status") in {"failed", "failed_image_url_unreachable"}:
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
