"""LinkedIn Flyer Agent - Posts the GridHack 2026 flyer to LinkedIn groups."""

import logging
import time
from dataclasses import dataclass, field

from .config import (
    EVENT_POST_TEXT,
    FLYER_IMAGE_PATH,
    TARGET_GROUPS,
    LinkedInConfig,
)
from .linkedin_api import LinkedInClient, LinkedInAPIError

logger = logging.getLogger(__name__)


@dataclass
class PostResult:
    group_name: str
    group_id: str
    category: str
    status: str  # "success", "failed", "skipped"
    post_id: str = ""
    error: str = ""


@dataclass
class AgentReport:
    total_groups: int = 0
    successful: int = 0
    failed: int = 0
    skipped: int = 0
    results: list[PostResult] = field(default_factory=list)
    feed_post: dict = field(default_factory=dict)

    def summary(self) -> str:
        lines = [
            "=" * 60,
            "LinkedIn Flyer Agent - Posting Report",
            "=" * 60,
            f"Total target groups: {self.total_groups}",
            f"Successful posts:    {self.successful}",
            f"Failed posts:        {self.failed}",
            f"Skipped (no ID):     {self.skipped}",
            "",
        ]
        if self.feed_post:
            lines.append(f"Personal feed post: {self.feed_post.get('status', 'N/A')}")
            lines.append("")

        for cat in ("climate", "energy", "ai"):
            cat_results = [r for r in self.results if r.category == cat]
            if cat_results:
                lines.append(f"--- {cat.upper()} groups ---")
                for r in cat_results:
                    icon = {
                        "success": "[OK]",
                        "failed": "[FAIL]",
                        "skipped": "[SKIP]",
                    }.get(r.status, "[??]")
                    lines.append(f"  {icon} {r.group_name}: {r.error or r.post_id}")
                lines.append("")
        return "\n".join(lines)


class LinkedInFlyerAgent:
    """Agent that posts the GridHack 2026 flyer to LinkedIn groups."""

    RATE_LIMIT_DELAY = 3  # seconds between posts to avoid rate limiting

    def __init__(
        self,
        config: LinkedInConfig | None = None,
        post_text: str = EVENT_POST_TEXT,
        image_path: str = FLYER_IMAGE_PATH,
        dry_run: bool = False,
    ):
        self.config = config or LinkedInConfig()
        self.client = LinkedInClient(self.config)
        self.post_text = post_text
        self.image_path = image_path
        self.dry_run = dry_run
        self.report = AgentReport()

    def validate(self) -> list[str]:
        errors = self.config.validate()
        if not self.post_text:
            errors.append("Post text cannot be empty")
        return errors

    def run(
        self,
        categories: list[str] | None = None,
        post_to_feed: bool = True,
    ) -> AgentReport:
        """Run the agent to post flyer to LinkedIn groups.

        Args:
            categories: Which group categories to target. Defaults to all.
            post_to_feed: Also post to personal feed.
        """
        errors = self.validate()
        if errors:
            logger.error("Validation failed: %s", errors)
            raise ValueError(f"Configuration errors: {errors}")

        categories = categories or list(TARGET_GROUPS.keys())
        person_urn = None
        image_urn = None

        if not self.dry_run:
            person_urn = self.client.get_person_urn()
            logger.info("Authenticated as: %s", person_urn)

            try:
                image_urn = self.client.upload_image(self.image_path, person_urn)
                logger.info("Flyer image uploaded: %s", image_urn)
            except (LinkedInAPIError, FileNotFoundError) as e:
                logger.warning("Image upload failed (%s), posting without image.", e)
                image_urn = None

        # Post to personal feed first
        if post_to_feed:
            self._post_to_feed(person_urn, image_urn)

        # Post to each group
        for category in categories:
            groups = TARGET_GROUPS.get(category, [])
            for group in groups:
                self.report.total_groups += 1
                result = self._post_to_group(
                    person_urn, image_urn, group, category
                )
                self.report.results.append(result)

                if result.status == "success":
                    time.sleep(self.RATE_LIMIT_DELAY)

        logger.info("\n%s", self.report.summary())
        return self.report

    def _post_to_feed(self, person_urn: str | None, image_urn: str | None):
        if self.dry_run:
            logger.info("[DRY RUN] Would post to personal feed")
            self.report.feed_post = {"status": "dry_run"}
            return

        try:
            result = self.client.create_post(
                author_urn=person_urn,
                text=self.post_text,
                image_urn=image_urn,
            )
            self.report.feed_post = result
            logger.info("Posted to personal feed: %s", result.get("post_id"))
        except LinkedInAPIError as e:
            logger.error("Failed to post to feed: %s", e)
            self.report.feed_post = {"status": "failed", "error": str(e)}

    def _post_to_group(
        self,
        person_urn: str | None,
        image_urn: str | None,
        group: dict,
        category: str,
    ) -> PostResult:
        group_name = group["name"]
        group_id = group["id"]

        if not group_id:
            logger.info("Skipping '%s' - no group ID configured", group_name)
            self.report.skipped += 1
            return PostResult(
                group_name=group_name,
                group_id="",
                category=category,
                status="skipped",
                error="No group ID configured",
            )

        if self.dry_run:
            logger.info("[DRY RUN] Would post to group '%s' (%s)", group_name, group_id)
            return PostResult(
                group_name=group_name,
                group_id=group_id,
                category=category,
                status="success",
                post_id="dry_run",
            )

        try:
            result = self.client.create_group_post(
                author_urn=person_urn,
                group_id=group_id,
                text=self.post_text,
                image_urn=image_urn,
            )
            self.report.successful += 1
            return PostResult(
                group_name=group_name,
                group_id=group_id,
                category=category,
                status="success",
                post_id=result.get("post_id", ""),
            )
        except LinkedInAPIError as e:
            logger.error("Failed to post to group '%s': %s", group_name, e)
            self.report.failed += 1
            return PostResult(
                group_name=group_name,
                group_id=group_id,
                category=category,
                status="failed",
                error=str(e),
            )
