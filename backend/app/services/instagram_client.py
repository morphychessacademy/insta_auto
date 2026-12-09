"""Official Meta Instagram Publishing & Insights API v22.0 Client (JSON-backed, retry-safe)."""

from __future__ import annotations

import time
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

import httpx

from app.config import get_settings
from app.services.storage_service import JsonStorageService


class InstagramAPIError(RuntimeError):
    """Raised when Meta Graph API rejects or fails a call."""


class InstagramPublishingService:
    """Implements Meta's official 2-step container publishing and Insights sync without duplicates."""

    def __init__(self, storage: Optional[JsonStorageService] = None) -> None:
        self.settings = get_settings()
        self.storage = storage or JsonStorageService()

    @property
    def base_url(self) -> str:
        if self.settings.ig_api_mode == "facebook_login":
            return f"https://graph.facebook.com/{self.settings.ig_graph_version}"
        return f"https://graph.instagram.com/{self.settings.ig_graph_version}"

    @property
    def has_credentials(self) -> bool:
        return bool(self.settings.ig_access_token.strip() and self.settings.ig_user_id.strip())

    def _already_published(self, post_uid: str) -> Optional[Dict[str, Any]]:
        history = self.storage.get_post_history()
        for pub in history.get("publications", []):
            if pub.get("post_uid") == post_uid and pub.get("status") == "published" and pub.get("ig_media_id"):
                return pub
        return None

    def publish_post(self, post_uid: str, *, max_url_wait_seconds: int = 45) -> Dict[str, Any]:
        """Publish a QA-passed post via Instagram Graph API with strict idempotency & HTTPS verification."""
        content_history = self.storage.get_content_history()
        post = next((p for p in content_history.get("posts", []) if p.get("post_uid") == post_uid), None)
        if not post:
            raise ValueError(f"Post '{post_uid}' not found in data/content_history.json.")

        # 1. Duplicate prevention guard
        existing = self._already_published(post_uid)
        if existing:
            self.storage.append_log(
                "WARNING",
                "instagram_publish",
                f"Skipped duplicate publish for {post_uid}; already published as {existing['ig_media_id']}.",
                post_uid=post_uid,
            )
            return existing

        # 2. Quality check guard
        if not post.get("quality_report", {}).get("passed"):
            raise InstagramAPIError(f"Post {post_uid} failed quality gate and cannot be published.")

        post_history = self.storage.get_post_history()
        state = self.storage.get_publishing_state()

        # 3. Credentials guard
        if not self.has_credentials:
            attempt = {
                "post_uid": post_uid,
                "status": "skipped_no_credentials",
                "ig_media_id": None,
                "container_id": None,
                "permalink": None,
                "attempted_at_utc": datetime.now(timezone.utc).isoformat(),
                "error_message": "IG_USER_ID or IG_ACCESS_TOKEN secret is not configured.",
            }
            post_history.setdefault("publications", []).insert(0, attempt)
            self.storage.save_post_history(post_history)
            state["token_status"] = "missing"
            state["last_status"] = "awaiting_instagram_secrets"
            state["last_error"] = attempt["error_message"]
            self.storage.save_publishing_state(state)
            self.storage.append_log("WARNING", "instagram_publish", attempt["error_message"], post_uid=post_uid)
            return attempt

        # 4. Resolve & verify public HTTPS JPEG URL before touching Meta API
        local_img = self.settings.project_root / post["image_repo_path"]
        url_info = self.storage.resolve_public_image_url(post["image_repo_path"], local_img, post_uid)
        public_url = url_info.get("public_url", "")
        reachable, reach_detail = self.storage.verify_public_url_reachable(
            public_url, max_wait_seconds=max_url_wait_seconds
        )
        if not reachable:
            attempt = {
                "post_uid": post_uid,
                "status": "failed_image_url_unreachable",
                "host_mode": url_info.get("host_mode"),
                "image_public_url": public_url,
                "ig_media_id": None,
                "attempted_at_utc": datetime.now(timezone.utc).isoformat(),
                "error_message": f"Public HTTPS image URL check failed: {reach_detail}",
            }
            post_history.setdefault("publications", []).insert(0, attempt)
            self.storage.save_post_history(post_history)
            state["last_status"] = "failed_image_url"
            state["last_error"] = attempt["error_message"]
            state["consecutive_failures"] = int(state.get("consecutive_failures", 0)) + 1
            self.storage.save_publishing_state(state)
            self.storage.append_log("ERROR", "instagram_publish", attempt["error_message"], post_uid=post_uid)
            return attempt

        post["image_public_url"] = public_url

        # 5. Two-step Meta Container Create -> Status Poll -> Publish
        try:
            with httpx.Client(timeout=30.0) as client:
                create_resp = client.post(
                    f"{self.base_url}/{self.settings.ig_user_id}/media",
                    data={
                        "image_url": public_url,
                        "caption": post["caption"],
                        "alt_text": f"Morphy Chess Academy - {post['headline']}"[:1000],
                        "access_token": self.settings.ig_access_token,
                    },
                )
                if create_resp.status_code >= 400:
                    raise InstagramAPIError(f"Container creation failed ({create_resp.status_code}): {create_resp.text}")
                container_id = create_resp.json().get("id")
                if not container_id:
                    raise InstagramAPIError(f"No container ID returned: {create_resp.text}")

                for _ in range(10):
                    st_resp = client.get(
                        f"{self.base_url}/{container_id}",
                        params={"fields": "status_code,status", "access_token": self.settings.ig_access_token},
                    )
                    if st_resp.status_code < 400:
                        code = st_resp.json().get("status_code", "FINISHED")
                        if code == "FINISHED":
                            break
                        if code in {"ERROR", "EXPIRED"}:
                            raise InstagramAPIError(f"Container failed with status {code}: {st_resp.text}")
                    time.sleep(2.0)

                pub_resp = client.post(
                    f"{self.base_url}/{self.settings.ig_user_id}/media_publish",
                    data={"creation_id": container_id, "access_token": self.settings.ig_access_token},
                )
                if pub_resp.status_code >= 400:
                    raise InstagramAPIError(f"Media publish failed ({pub_resp.status_code}): {pub_resp.text}")
                ig_media_id = pub_resp.json().get("id")
                if not ig_media_id:
                    raise InstagramAPIError(f"Publish returned no media ID: {pub_resp.text}")

                permalink = None
                meta_resp = client.get(
                    f"{self.base_url}/{ig_media_id}",
                    params={"fields": "id,permalink", "access_token": self.settings.ig_access_token},
                )
                if meta_resp.status_code < 400:
                    permalink = meta_resp.json().get("permalink")

            now_iso = datetime.now(timezone.utc).isoformat()
            record = {
                "post_uid": post_uid,
                "category": post["category"],
                "template_code": post["template_code"],
                "headline": post["headline"],
                "api_mode": self.settings.ig_api_mode,
                "host_mode": url_info.get("host_mode"),
                "image_public_url": public_url,
                "container_id": container_id,
                "ig_media_id": ig_media_id,
                "permalink": permalink,
                "status": "published",
                "published_at_utc": now_iso,
                "attempted_at_utc": now_iso,
                "error_message": None,
            }
            post_history.setdefault("publications", []).insert(0, record)
            self.storage.save_post_history(post_history)

            post["status"] = "published"
            post["ig_media_id"] = ig_media_id
            post["ig_permalink"] = permalink
            self.storage.save_content_history(content_history)

            state["last_published_post_uid"] = post_uid
            state["last_published_at_utc"] = now_iso
            state["last_status"] = "published"
            state["consecutive_failures"] = 0
            state["token_status"] = "valid"
            state["last_error"] = None
            state["pending_publish_uids"] = [u for u in state.get("pending_publish_uids", []) if u != post_uid]
            self.storage.save_publishing_state(state)

            self.storage.append_log(
                "INFO",
                "instagram_publish",
                f"Published {post_uid} to Instagram (ig_media_id={ig_media_id})",
                post_uid=post_uid,
                details={"permalink": permalink, "host_mode": url_info.get("host_mode")},
            )
            return record

        except Exception as exc:
            err_str = str(exc)
            is_token_err = '"code":190' in err_str or "OAuthException" in err_str or "expired" in err_str.lower()
            now_iso = datetime.now(timezone.utc).isoformat()
            failed = {
                "post_uid": post_uid,
                "category": post["category"],
                "template_code": post["template_code"],
                "headline": post["headline"],
                "api_mode": self.settings.ig_api_mode,
                "image_public_url": public_url,
                "ig_media_id": None,
                "status": "failed",
                "attempted_at_utc": now_iso,
                "error_message": err_str,
            }
            post_history.setdefault("publications", []).insert(0, failed)
            self.storage.save_post_history(post_history)

            post["status"] = "failed"
            self.storage.save_content_history(content_history)

            state["last_status"] = "publish_failed"
            state["consecutive_failures"] = int(state.get("consecutive_failures", 0)) + 1
            state["token_status"] = "expired_or_invalid" if is_token_err else state.get("token_status", "unverified")
            state["last_error"] = err_str
            self.storage.save_publishing_state(state)

            self.storage.append_log("ERROR", "instagram_publish", f"Publish failed for {post_uid}: {err_str}", post_uid=post_uid)
            return failed

    def sync_analytics(self, max_posts: int = 15) -> Dict[str, Any]:
        """Fetch real Instagram Insights for published posts into data/analytics_history.json."""
        if not self.has_credentials:
            return {"synced": 0, "authorized": False}

        content_history = self.storage.get_content_history()
        published = [p for p in content_history.get("posts", []) if p.get("status") == "published" and p.get("ig_media_id")]
        analytics_data = self.storage.get_analytics_history()
        existing_map = {r["post_uid"]: r for r in analytics_data.get("records", [])}

        synced = 0
        with httpx.Client(timeout=20.0) as client:
            for post in published[:max_posts]:
                media_id = post["ig_media_id"]
                try:
                    resp = client.get(
                        f"{self.base_url}/{media_id}/insights",
                        params={
                            "metric": "reach,views,likes,comments,shares,saved",
                            "access_token": self.settings.ig_access_token,
                        },
                    )
                    if resp.status_code >= 400:
                        continue
                    parsed: Dict[str, int] = {}
                    for entry in resp.json().get("data", []):
                        name = entry.get("name")
                        vals = entry.get("values", [])
                        if name and vals:
                            parsed[name] = int(vals[0].get("value", 0))
                    reach = parsed.get("reach")
                    interactions = sum(parsed.get(k, 0) for k in ("likes", "comments", "shares", "saved"))
                    eng_rate = round((interactions / reach) * 100.0, 2) if reach and reach > 0 else None

                    existing_map[post["post_uid"]] = {
                        "post_uid": post["post_uid"],
                        "ig_media_id": media_id,
                        "category": post["category"],
                        "template_code": post["template_code"],
                        "headline": post["headline"],
                        "reach": reach,
                        "views": parsed.get("views"),
                        "likes": parsed.get("likes"),
                        "comments": parsed.get("comments"),
                        "shares": parsed.get("shares"),
                        "saved": parsed.get("saved"),
                        "engagement_rate": eng_rate,
                        "fetched_at_utc": datetime.now(timezone.utc).isoformat(),
                    }
                    synced += 1
                except Exception:
                    continue

        records = list(existing_map.values())
        cat_totals: Dict[str, Dict[str, Any]] = {}
        for r in records:
            c = r["category"]
            bucket = cat_totals.setdefault(c, {"posts": 0, "reach": 0, "views": 0, "likes": 0, "saved": 0})
            bucket["posts"] += 1
            bucket["reach"] += r.get("reach") or 0
            bucket["views"] += r.get("views") or 0
            bucket["likes"] += r.get("likes") or 0
            bucket["saved"] += r.get("saved") or 0

        analytics_data["last_synced_utc"] = datetime.now(timezone.utc).isoformat()
        analytics_data["records"] = records
        analytics_data["category_totals"] = cat_totals
        self.storage.save_analytics_history(analytics_data)
        return {"synced": synced, "authorized": True}
