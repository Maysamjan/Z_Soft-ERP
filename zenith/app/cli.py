"""Headless command-line interface.

Useful for automated setup, CI and environments without a display. It exercises
exactly the same services as the GUI, so it doubles as a smoke test that the
whole stack is wired correctly.

Examples::

    python -m zenith.app.cli list-profiles
    python -m zenith.app.cli setup --profile MOBILE_SHOP --name "Kabul Mobiles" \
        --admin admin --password admin123
    python -m zenith.app.cli info
"""

from __future__ import annotations

import argparse
import sys

from zenith.app.bootstrap import bootstrap
from zenith.app.paths import get_app_paths
from zenith.core.config import configure_logging
from zenith.profiles.registry import ProfileRegistry
from zenith.setup import SetupRequest, SetupService, is_setup_complete


def _cmd_list_profiles(_: argparse.Namespace) -> int:
    registry = ProfileRegistry()
    for category, definitions in registry.by_category().items():
        print(f"\n{category.upper()}")
        for definition in definitions:
            print(f"  {definition.profile_code:<24} {definition.display_name}")
    return 0


def _cmd_setup(args: argparse.Namespace) -> int:
    paths = get_app_paths().ensure()
    if is_setup_complete(paths) and not args.force:
        print("Setup already completed. Use --force to re-run (data is preserved).")
        return 1
    result = SetupService(paths).run(
        SetupRequest(
            profile_code=args.profile,
            business_name=args.name,
            admin_username=args.admin,
            admin_password=args.password,
            owner_name=args.owner,
        )
    )
    print(f"Installed profile: {result.profile.display_name}")
    print(f"Applied migrations: {', '.join(result.applied_migrations) or 'none'}")
    print(f"Database: {paths.database_file}")
    return 0


def _cmd_info(_: argparse.Namespace) -> int:
    paths = get_app_paths().ensure()
    if not is_setup_complete(paths):
        print("Not set up yet. Run 'setup' first.")
        return 1
    context = bootstrap(paths)
    if context is None:
        print("Could not bootstrap the installation.")
        return 1
    print(f"Business profile : {context.profile.display_name} ({context.profile.profile_code})")
    print(f"Category         : {context.profile.category}")
    print(f"Enabled modules  : {', '.join(sorted(context.modules.enabled))}")
    print(f"Database         : {context.paths.database_file}")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="zenith", description="Zenith Business ERP CLI")
    configure_logging(get_app_paths().ensure().logs)
    sub = parser.add_subparsers(dest="command", required=True)

    sub.add_parser("list-profiles", help="List all available business profiles")

    setup = sub.add_parser("setup", help="Run first-run setup for a profile")
    setup.add_argument("--profile", required=True)
    setup.add_argument("--name", required=True, help="Business name")
    setup.add_argument("--admin", default="admin")
    setup.add_argument("--password", required=True)
    setup.add_argument("--owner", default=None)
    setup.add_argument("--force", action="store_true")

    sub.add_parser("info", help="Show the installed profile and modules")

    args = parser.parse_args(argv)
    handlers = {
        "list-profiles": _cmd_list_profiles,
        "setup": _cmd_setup,
        "info": _cmd_info,
    }
    return handlers[args.command](args)


if __name__ == "__main__":
    raise SystemExit(main())
