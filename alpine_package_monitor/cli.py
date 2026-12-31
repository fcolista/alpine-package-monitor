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

    subparsers = parser.add_subparsers(dest="command", help="Available commands")

    # Check command (default)
    check_parser = subparsers.add_parser("check", help="Run package check (default)")
    add_common_args(check_parser)
    check_parser.add_argument(
        "--format",
        choices=["console", "json", "csv"],
        default="console",
        help="Output format (default: console)",
    )
    check_parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Do everything except sending notifications and saving history.",
    )
    check_parser.add_argument(
        "--filter",
        type=str,
        default="",
        help="Comma-separated list of categories to show (upgrade, up-to-date, no-version, downgrade, invalid). Default: all",
    )

    # Serve command
    serve_parser = subparsers.add_parser("serve", help="Start web server")
    add_common_args(serve_parser)
    serve_parser.add_argument(
        "--host",
        type=str,
        default="127.0.0.1",
        help="Host to bind (default: 127.0.0.1)",
    )
    serve_parser.add_argument(
        "--port",
        type=int,
        default=8080,
        help="Port to bind (default: 8080)",
    )
    serve_parser.add_argument(
        "--reload",
        action="store_true",
        help="Enable auto-reload for development",
    )

    return parser


def add_common_args(parser: argparse.ArgumentParser) -> None:
    parser.add_argument(
        "--config",
        type=str,
        default=str(DEFAULT_CONFIG_PATH),
        help=f"Path to configuration YAML (default: {DEFAULT_CONFIG_PATH})",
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


def run_check(args: argparse.Namespace) -> int:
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


def run_serve(args: argparse.Namespace) -> int:
    import uvicorn

    logging.basicConfig(
        level=max(logging.WARNING - (args.verbose * 10), logging.DEBUG),
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    )

    logger.info("Starting web server on %s:%d", args.host, args.port)

    uvicorn.run(
        "alpine_package_monitor.web.main:app",
        host=args.host,
        port=args.port,
        reload=args.reload,
        log_level=logging.getLevelName(
            max(logging.WARNING - (args.verbose * 10), logging.DEBUG)
        ).lower(),
    )
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    # Default to check command if no subcommand given
    if not args.command:
        args.command = "check"

    if args.command == "check":
        return run_check(args)
    elif args.command == "serve":
        return run_serve(args)
    else:
        parser.print_help()
        return 1


if __name__ == "__main__":
    sys.exit(main())