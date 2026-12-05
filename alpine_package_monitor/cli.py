"""Command-line interface for alpine-package-monitor."""

from __future__ import annotations

import argparse
import logging
import sys

from .config import DEFAULT_CONFIG_PATH, AppConfig
from .main import run_monitor

logger = logging.getLogger(__name__)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="alpine-package-monitor",
        description="Monitor Alpine Linux aports packages for new upstream versions.",
    )
    parser.add_argument(
        "--version",
        action="version",
        version="alpine-package-monitor %(prog)s",
    )
    parser.add_argument(
        "--config",
        type=str,
        default=str(DEFAULT_CONFIG_PATH),
        help=f"Path to configuration YAML (default: {DEFAULT_CONFIG_PATH})",
    )
    parser.add_argument(
        "--format",
        choices=["console", "json", "csv"],
        default="console",
        help="Output format (default: console)",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Do everything except sending notifications and saving history.",
    )
    parser.add_argument(
        "--verbose",
        "-v",
        action="count",
        default=0,
        help="Increase verbosity (use -v or -vv)",
    )
    parser.add_argument(
        "--no-telegram",
        action="store_true",
        help="Disable Telegram notifications even if configured.",
    )
    parser.add_argument(
        "--filter",
        type=str,
        default="",
        help="Comma-separated list of categories to show (upgrade, up-to-date, no-version, downgrade, invalid). Default: all",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    logging.basicConfig(
        level=max(logging.WARNING - (args.verbose * 10), logging.DEBUG),
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    )

    try:
        config = AppConfig.from_file(args.config)
    except SystemExit as exc:
        print(exc, file=sys.stderr)
        return 1

    errors = config.validate()
    if errors:
        print(
            f"Missing configuration keys: {', '.join(errors)}",
            file=sys.stderr,
        )
        return 1

    if args.no_telegram:
        config.telegram_bot_token = None
        config.telegram_chat_id = None

    try:
        results = run_monitor(
            config=config,
            output_format=args.format,
            dry_run=args.dry_run,
        )
    except Exception:
        logger.exception("Fatal error")
        return 1

    # Apply filter if specified
    if args.filter:
        filter_set = {f.strip().lower() for f in args.filter.split(",")}
        results = {k: v for k, v in results.items() if k.lower() in filter_set}

    if args.format == "console":
        from .report import format_console

        print(format_console(results))
    elif args.format == "json":
        from .report import format_json

        print(format_json(results))
    elif args.format == "csv":
        from .report import format_csv

        print(format_csv(results))

    return 0


if __name__ == "__main__":
    sys.exit(main())
