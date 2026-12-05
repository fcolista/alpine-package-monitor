"""Alpine-specific version comparison logic."""

from __future__ import annotations

import re
from dataclasses import dataclass

from packaging import version as packaging_version


@dataclass
class ParsedAlpineVersion:
    """Result of parsing an Alpine package version string."""

    original: str
    base: str
    release: str | None  # e.g. "r0", "r1" or None
    parsed: packaging_version.Version

    @property
    def release_number(self) -> int:
        """Return the numeric part of pkgrel, or 0 if absent/invalid."""
        if not self.release:
            return 0
        match = re.search(r"(\d+)", self.release)
        return int(match.group(1)) if match else 0


def parse_apk_version(version_string: str) -> ParsedAlpineVersion:
    """Parse an Alpine APKBUILD version string into components.

    Alpine versions look like ``1.2.3-r0`` where ``1.2.3`` is the upstream
    version and ``-r0`` is the Alpine package release (pkgrel).

    The upstream base is normalised so that ``packaging`` can digest it:
    underscores become hyphens (``_p1`` -> ``-p1``), which is closer to PEP 440.
    """
    original = version_string or ""
    base: str = original
    release: str | None = None

    # Split off the Alpine pkgrel (e.g. "-r0", "-r12")
    if "-" in original:
        parts = original.rsplit("-", 1)
        if len(parts) == 2 and parts[1].startswith("r"):
            base, release = parts[0], parts[1]

    # Normalise for packaging.version
    normalised = base.replace("_", "-")

    try:
        parsed = packaging_version.parse(normalised)
    except packaging_version.InvalidVersion:
        # Fallback: treat as a legacy/lexicographic version
        parsed = packaging_version.parse("0")

    return ParsedAlpineVersion(
        original=original,
        base=base,
        release=release,
        parsed=parsed,
    )


def compare_alpine_versions(current: str, latest: str) -> tuple[str, str]:
    """Compare current (APKBUILD) vs latest (upstream) Alpine versions.

    Returns a tuple of ``(category, message_key)`` where category is one of:
    ``upgrade``, ``up-to-date``, ``downgrade``, ``invalid``.
    """
    cur = parse_apk_version(current)
    lat = parse_apk_version(latest)

    if cur.parsed == lat.parsed:
        # Same upstream version: decide by Alpine pkgrel
        cur_rel = cur.release_number
        lat_rel = lat.release_number
        if cur_rel > lat_rel:
            return "downgrade", "current_newer_release"
        if cur_rel < lat_rel:
            return "upgrade", "newer_release"
        return "up-to-date", "same_version"

    if lat.parsed > cur.parsed:
        return "upgrade", "newer_upstream"

    return "downgrade", "current_newer_upstream"
