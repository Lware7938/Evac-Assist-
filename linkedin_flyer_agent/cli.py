"""CLI entry point for the LinkedIn Flyer Agent."""

import argparse
import logging
import sys
import webbrowser

from .agent import LinkedInFlyerAgent
from .auth_server import wait_for_auth_code
from .config import LinkedInConfig


def setup_logging(verbose: bool = False):
    level = logging.DEBUG if verbose else logging.INFO
    logging.basicConfig(
        level=level,
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )


def cmd_auth(args):
    """Authenticate with LinkedIn and print the access token."""
    config = LinkedInConfig()
    if not config.client_id or not config.client_secret:
        print("Error: Set LINKEDIN_CLIENT_ID and LINKEDIN_CLIENT_SECRET env vars.")
        sys.exit(1)

    from .linkedin_api import LinkedInClient

    client = LinkedInClient(config)
    auth_url = client.get_auth_url()

    print(f"\nOpening browser for LinkedIn authorization...\n")
    print(f"If the browser doesn't open, visit:\n{auth_url}\n")
    webbrowser.open(auth_url)

    print("Waiting for authorization callback...")
    code = wait_for_auth_code()
    if not code:
        print("Error: Timed out waiting for authorization.")
        sys.exit(1)

    token = client.exchange_code_for_token(code)
    print(f"\nAccess token obtained successfully!")
    print(f"\nSet this environment variable to use the agent:")
    print(f"  export LINKEDIN_ACCESS_TOKEN='{token}'")


def cmd_post(args):
    """Post the flyer to LinkedIn groups."""
    config = LinkedInConfig()
    agent = LinkedInFlyerAgent(config=config, dry_run=args.dry_run)

    errors = agent.validate()
    if errors:
        print(f"Configuration errors:")
        for e in errors:
            print(f"  - {e}")
        print("\nRun 'python -m linkedin_flyer_agent auth' first, or set LINKEDIN_ACCESS_TOKEN.")
        sys.exit(1)

    categories = args.categories.split(",") if args.categories else None
    report = agent.run(categories=categories, post_to_feed=not args.no_feed)
    print(report.summary())


def cmd_preview(args):
    """Preview the post content without sending."""
    from .config import EVENT_POST_TEXT, TARGET_GROUPS

    print("=" * 60)
    print("POST PREVIEW")
    print("=" * 60)
    print(EVENT_POST_TEXT)
    print()
    print("=" * 60)
    print("TARGET GROUPS")
    print("=" * 60)
    for category, groups in TARGET_GROUPS.items():
        print(f"\n--- {category.upper()} ---")
        for g in groups:
            status = f"ID: {g['id']}" if g["id"] else "No ID (will be skipped)"
            print(f"  {g['name']} - {status}")


def main():
    parser = argparse.ArgumentParser(
        description="LinkedIn Flyer Agent - Post GridHack 2026 flyer to LinkedIn groups"
    )
    parser.add_argument("-v", "--verbose", action="store_true", help="Verbose output")
    subparsers = parser.add_subparsers(dest="command", help="Available commands")

    # auth
    subparsers.add_parser("auth", help="Authenticate with LinkedIn")

    # post
    post_parser = subparsers.add_parser("post", help="Post flyer to groups")
    post_parser.add_argument(
        "--dry-run", action="store_true", help="Simulate without actually posting"
    )
    post_parser.add_argument(
        "--categories",
        type=str,
        default=None,
        help="Comma-separated categories: climate,energy,ai",
    )
    post_parser.add_argument(
        "--no-feed", action="store_true", help="Skip posting to personal feed"
    )

    # preview
    subparsers.add_parser("preview", help="Preview post content and target groups")

    args = parser.parse_args()
    setup_logging(args.verbose)

    if args.command == "auth":
        cmd_auth(args)
    elif args.command == "post":
        cmd_post(args)
    elif args.command == "preview":
        cmd_preview(args)
    else:
        parser.print_help()


if __name__ == "__main__":
    main()
