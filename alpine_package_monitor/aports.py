"""APKBUILD parsing and aports repository handling."""

from __future__ import annotations

import logging
import os
import re
import subprocess
from dataclasses import dataclass, field
from pathlib import Path

logger = logging.getLogger(__name__)


@dataclass
class PackageInfo:
    """Information extracted from an APKBUILD file."""

    pkgname: str
    pkgver: str
    pkgreal: str | None = None
    pkgname_python: str | None = None
    path: str = ""


@dataclass
class AportsResult:
    """Result of scanning the aports repository."""

    packages: dict[str, PackageInfo] = field(default_factory=dict)
    errors: list[str] = field(default_factory=list)


def update_repo(repo_url: str, target_dir: str | Path) -> None:
    """Clone or update the aports repository using git."""
    target = Path(target_dir)

    if target.exists() and (target / ".git").exists():
        logger.info("Updating %s...", target)
        result = subprocess.run(
            ["git", "-C", str(target), "pull", "--rebase"],
            check=False,
            capture_output=True,
            text=True,
        )
        if result.returncode != 0:
            logger.warning("git pull failed: %s", result.stderr.strip())
    else:
        if target.exists():
            logger.warning(
                "%s exists but is not a git repo; removing and recloning", target
            )
            import shutil

            shutil.rmtree(target, ignore_errors=True)

        logger.info("Cloning %s (this may take a while)...", repo_url)
        # Stream output in real-time so user sees progress
        proc = subprocess.Popen(
            ["git", "clone", "--depth=1", repo_url, str(target)],
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            bufsize=1,
        )
        output_lines = []
        assert proc.stdout is not None
        for line in proc.stdout:
            line = line.rstrip()
            output_lines.append(line)
            # Show progress lines (containing "Receiving", "Resolving", "Cloning", etc.)
            if any(
                keyword in line.lower()
                for keyword in ["receiving", "resolving", "cloning", "remote:", "compressing"]
            ):
                logger.info("  %s", line)
            elif line.strip():
                logger.debug("  %s", line)

        proc.wait()
        if proc.returncode != 0:
            error_output = "\n".join(output_lines)
            raise RuntimeError(f"git clone failed:\n{error_output}")

        logger.info("Clone completed successfully")


def _extract_field(content: str, pattern: str) -> str | None:
    """Extract a single field value from APKBUILD content using regex."""
    match = re.search(pattern, content, re.MULTILINE)
    if not match:
        return None
    return match.group(1).strip(" '\"").strip()


def extract_package_info(apkbuild_path: str | Path) -> PackageInfo | None:
    """Extract package metadata from a single APKBUILD file."""
    path = Path(apkbuild_path)
    try:
        content = path.read_text(encoding="utf-8", errors="replace")
    except OSError as exc:
        logger.error("Cannot read %s: %s", path, exc)
        return None

    pkgname = _extract_field(content, r"^pkgname=(.+)$")
    pkgver = _extract_field(content, r"^pkgver=(.+)$")
    pkgreal = _extract_field(content, r"^_pkgreal=(.+)$")
    pkgname_python = _extract_field(content, r"^_pkgname=(.+)$")

    if not pkgname or not pkgver:
        return None

    return PackageInfo(
        pkgname=pkgname,
        pkgver=pkgver,
        pkgreal=pkgreal,
        pkgname_python=pkgname_python,
        path=str(path),
    )


def find_maintainer_packages(
    aports_dir: str | Path,
    maintainer: str,
) -> AportsResult:
    """Walk the aports tree and collect packages maintained by *maintainer*."""
    root = Path(aports_dir)
    result = AportsResult()

    if not root.exists():
        result.errors.append(f"aports directory not found: {root}")
        return result

    # Build search patterns from the maintainer string
    patterns: list[str] = []
    if maintainer:
        patterns.append(maintainer)
        if "<" in maintainer:
            name_part = maintainer.split("<")[0].strip()
            if name_part:
                patterns.append(name_part)
            email_part = (
                maintainer.split("<")[1].split(">")[0] if ">" in maintainer else ""
            )
            if email_part:
                patterns.append(email_part)
    patterns = [p for p in patterns if p]

    logger.info("Searching for maintainer patterns: %s", patterns)

    for dirpath, _dirs, files in os.walk(root):
        if "APKBUILD" not in files:
            continue

        apkbuild_path = Path(dirpath) / "APKBUILD"
        try:
            content = apkbuild_path.read_text(encoding="utf-8", errors="replace")
        except OSError as exc:
            result.errors.append(f"Cannot read {apkbuild_path}: {exc}")
            continue

        # Look for a maintainer line matching any pattern
        matched = False
        for line in content.splitlines():
            if not line.startswith("# Maintainer:"):
                continue
            line_lower = line.lower()
            if any(p.lower() in line_lower for p in patterns):
                matched = True
                break

        if not matched:
            continue

        info = extract_package_info(apkbuild_path)
        if info:
            result.packages[info.pkgname] = info
            logger.info("Found package: %s (version %s)", info.pkgname, info.pkgver)

    return result
