"""LinkedIn API client for posting to groups and personal feed."""

import json
import logging
import time
from pathlib import Path
from urllib.parse import urlencode

import requests

from .config import LinkedInConfig

logger = logging.getLogger(__name__)

AUTH_URL = "https://www.linkedin.com/oauth/v2/authorization"
TOKEN_URL = "https://www.linkedin.com/oauth/v2/accessToken"
API_BASE = "https://api.linkedin.com/v2"
REST_BASE = "https://api.linkedin.com/rest"


class LinkedInAPIError(Exception):
    def __init__(self, status_code: int, message: str):
        self.status_code = status_code
        super().__init__(f"LinkedIn API error {status_code}: {message}")


class LinkedInClient:
    """Client for LinkedIn API v2 / REST API."""

    SCOPES = ["openid", "profile", "w_member_social"]

    def __init__(self, config: LinkedInConfig):
        self.config = config
        self.session = requests.Session()
        if config.access_token:
            self._set_auth_headers(config.access_token)

    def _set_auth_headers(self, token: str):
        self.session.headers.update(
            {
                "Authorization": f"Bearer {token}",
                "X-Restli-Protocol-Version": "2.0.0",
                "LinkedIn-Version": "202401",
            }
        )

    # --- OAuth 2.0 flow ---

    def get_auth_url(self, state: str = "random_state") -> str:
        params = {
            "response_type": "code",
            "client_id": self.config.client_id,
            "redirect_uri": self.config.redirect_uri,
            "state": state,
            "scope": " ".join(self.SCOPES),
        }
        return f"{AUTH_URL}?{urlencode(params)}"

    def exchange_code_for_token(self, code: str) -> str:
        resp = requests.post(
            TOKEN_URL,
            data={
                "grant_type": "authorization_code",
                "code": code,
                "redirect_uri": self.config.redirect_uri,
                "client_id": self.config.client_id,
                "client_secret": self.config.client_secret,
            },
        )
        if resp.status_code != 200:
            raise LinkedInAPIError(resp.status_code, resp.text)
        token = resp.json()["access_token"]
        self._set_auth_headers(token)
        return token

    # --- Profile ---

    def get_profile(self) -> dict:
        resp = self.session.get(f"{API_BASE}/userinfo")
        if resp.status_code != 200:
            raise LinkedInAPIError(resp.status_code, resp.text)
        return resp.json()

    def get_person_urn(self) -> str:
        profile = self.get_profile()
        return f"urn:li:person:{profile['sub']}"

    # --- Image upload ---

    def upload_image(self, image_path: str, owner_urn: str) -> str:
        register_body = {
            "initializeUploadRequest": {
                "owner": owner_urn,
            }
        }
        resp = self.session.post(
            f"{REST_BASE}/images?action=initializeUpload",
            headers={"Content-Type": "application/json"},
            json=register_body,
        )
        if resp.status_code not in (200, 201):
            raise LinkedInAPIError(resp.status_code, resp.text)

        upload_data = resp.json()["value"]
        upload_url = upload_data["uploadUrl"]
        image_urn = upload_data["image"]

        img_bytes = Path(image_path).read_bytes()
        upload_resp = self.session.put(
            upload_url,
            data=img_bytes,
            headers={"Content-Type": "application/octet-stream"},
        )
        if upload_resp.status_code not in (200, 201):
            raise LinkedInAPIError(upload_resp.status_code, upload_resp.text)

        logger.info("Image uploaded: %s", image_urn)
        return image_urn

    # --- Post to personal feed ---

    def create_post(
        self,
        author_urn: str,
        text: str,
        image_urn: str | None = None,
        visibility: str = "PUBLIC",
    ) -> dict:
        post_body: dict = {
            "author": author_urn,
            "lifecycleState": "PUBLISHED",
            "visibility": visibility,
            "commentary": text,
            "distribution": {
                "feedDistribution": "MAIN_FEED",
                "targetEntities": [],
                "thirdPartyDistributionChannels": [],
            },
        }
        if image_urn:
            post_body["content"] = {
                "media": {
                    "id": image_urn,
                    "title": "GridHack 2026 - AI-Augmented Audit Competition",
                }
            }

        resp = self.session.post(
            f"{REST_BASE}/posts",
            headers={"Content-Type": "application/json"},
            json=post_body,
        )
        if resp.status_code not in (200, 201):
            raise LinkedInAPIError(resp.status_code, resp.text)
        post_id = resp.headers.get("x-restli-id", "unknown")
        logger.info("Post created: %s", post_id)
        return {"post_id": post_id, "status": "published"}

    # --- Post to a group ---

    def create_group_post(
        self,
        author_urn: str,
        group_id: str,
        text: str,
        image_urn: str | None = None,
    ) -> dict:
        post_body: dict = {
            "author": author_urn,
            "lifecycleState": "PUBLISHED",
            "visibility": "CONTAINER",
            "commentary": text,
            "distribution": {
                "feedDistribution": "NONE",
                "targetEntities": [],
                "thirdPartyDistributionChannels": [],
            },
            "containerEntity": f"urn:li:group:{group_id}",
        }
        if image_urn:
            post_body["content"] = {
                "media": {
                    "id": image_urn,
                    "title": "GridHack 2026 - AI-Augmented Audit Competition",
                }
            }

        resp = self.session.post(
            f"{REST_BASE}/posts",
            headers={"Content-Type": "application/json"},
            json=post_body,
        )
        if resp.status_code not in (200, 201):
            raise LinkedInAPIError(resp.status_code, resp.text)
        post_id = resp.headers.get("x-restli-id", "unknown")
        logger.info("Group post created in group %s: %s", group_id, post_id)
        return {"post_id": post_id, "group_id": group_id, "status": "published"}

    # --- Search groups ---

    def search_groups(self, keywords: str, count: int = 10) -> list[dict]:
        """Search for LinkedIn groups by keywords.

        Note: LinkedIn's group search API has limited availability.
        This serves as a helper; you may need to find group IDs manually.
        """
        params = {
            "q": "search",
            "keywords": keywords,
            "count": count,
        }
        resp = self.session.get(f"{API_BASE}/groups", params=params)
        if resp.status_code != 200:
            logger.warning(
                "Group search may not be available via API (status %d). "
                "Consider finding group IDs manually from LinkedIn.",
                resp.status_code,
            )
            return []
        return resp.json().get("elements", [])
