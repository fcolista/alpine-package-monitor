"""Core orchestration logic for the package monitor."""

from __future__ import annotations

import asyncio
import logging
from typing import Any

from .api import ReleaseMonitoringClient
from .aports import find_maintainer_packages, update_repo
from .config import AppConfig
from .history import VersionHistory
from .notifier import Notifier
from .report import build_result_dict
from .versions import compare_alpine_versions

logger = logging.getLogger(__name__)


async def _check_single_package(
    package: str,
    info: Any,
    client: ReleaseMonitoringClient,
    history: VersionHistory,
    check_interval_days: int,
) -> tuple[str, str]:
    """Check one package and return (category, message)."""
    current_version = info.pkgver

    # Try alternative names: pkgreal (Perl), pkgname_python (Python), then pkgname
    candidate_names = [
        info.pkgreal,
        info.pkgname_python,
        package,
    ]
    candidate_names = [n for n in candidate_names if n]

    latest_version: str | None = None
    for name in candidate_names:
        latest_version = await client.get_latest_version(name)
        if latest_version:
            break

    # Always record the check in history
    history.update(package, current_version, latest_version)

    if latest_version is None:
        return (
            "no-version",
            f"❌ {package}: No version information found in release-monitoring.org",
        )

    category, _key = compare_alpine_versions(current_version, latest_version)

    messages = {
        "upgrade": (
            "upgrade",
            f"🚀 Upgrade available for {package}: {current_version} -> {latest_version}",
        ),
        "up-to-date": (
            "up-to-date",
            f"✅ {package} is up to date ({current_version})",
        ),
        "downgrade": (
            "downgrade",
            f"⚠️ {package}: Current version ({current_version}) is newer than latest ({latest_version})",
        ),
        "invalid": (
            "invalid",
            f"❌ {package}: Invalid version format (current: {current_version}, latest: {latest_version})",
        ),
    }
    return messages[category]


async def run_monitor_async(
    config: AppConfig,
    output_format: str = "console",
    dry_run: bool = False,
) -> dict[str, list[str]]:
    """Run the full monitoring cycle asynchronously.

    Returns a categorized results dict ready for reporting.
    """
    # 1. Update aports repository
    update_repo(config.aports_repo_url, config.aports_dir)

    # 2. Find maintainer packages
    scan = find_maintainer_packages(config.aports_dir, config.maintainer)
    if scan.errors:
        for err in scan.errors:
            logger.warning("%s", err)

    packages = scan.packages
    if not packages:
        logger.info("No packages found maintained by %s", config.maintainer)
        return {}

    logger.info("Found %d packages maintained by %s", len(packages), config.maintainer)

    # 3. Load history and filter by check interval
    history = VersionHistory(config.version_history_file)
    history.load()

    packages_to_check = {
        pkg: info
        for pkg, info in packages.items()
        if history.should_check(pkg, config.check_interval_days)
    }

    if not packages_to_check:
        logger.info("No packages need checking at this time.")
        return {}

    logger.info("Checking %d packages...", len(packages_to_check))

    # 4. Check versions concurrently
    categorized: list[tuple[str, str]] = []

    async with ReleaseMonitoringClient(
        api_url=config.release_monitoring_api_url,
        api_key=config.api_key,
        distribution=config.distribution,
    ) as client:
        tasks = []
        for package, info in packages_to_check.items():
            tasks.append(
                _check_single_package(
                    package,
                    info,
                    client,
                    history,
                    config.check_interval_days,
                )
            )
        results = await asyncio.gather(*tasks)
        categorized.extend(results)

    # 5. Save history (unless dry-run)
    if not dry_run:
        history.save()

    # 6. Notify (unless dry-run)
    notifier = Notifier(
        bot_token=config.telegram_bot_token,
        chat_id=config.telegram_chat_id,
        enabled=not dry_run,
    )

    for category, message in categorized:
        if category == "upgrade":
            await notifier.notify(message)
        else:
            notifier.console(message)

    return build_result_dict(categorized)


def run_monitor(
    config: AppConfig,
    output_format: str = "console",
    dry_run: bool = False,
) -> dict[str, list[str]]:
    """Synchronous wrapper around run_monitor_async."""
    return asyncio.run(run_monitor_async(config, output_format, dry_run))
