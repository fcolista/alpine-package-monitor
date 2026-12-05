"""Tests for APKBUILD parsing."""

import tempfile
from pathlib import Path

from alpine_package_monitor.aports import extract_package_info


def test_extract_basic_fields():
    content = """# Maintainer: Test <test@example.org>
pkgname=foo
pkgver=1.2.3
pkgrel=1
"""
    with tempfile.TemporaryDirectory() as tmp:
        apkbuild = Path(tmp) / "APKBUILD"
        apkbuild.write_text(content)
        info = extract_package_info(apkbuild)
        assert info is not None
        assert info.pkgname == "foo"
        assert info.pkgver == "1.2.3"


def test_extract_with_pkgreal():
    content = """pkgname=perl-foo
pkgver=1.0
_pkgreal=Foo-Bar
"""
    with tempfile.TemporaryDirectory() as tmp:
        apkbuild = Path(tmp) / "APKBUILD"
        apkbuild.write_text(content)
        info = extract_package_info(apkbuild)
        assert info is not None
        assert info.pkgreal == "Foo-Bar"


def test_extract_with_pkgname_python():
    content = """pkgname=python-foo
pkgver=2.0
_pkgname=foo
"""
    with tempfile.TemporaryDirectory() as tmp:
        apkbuild = Path(tmp) / "APKBUILD"
        apkbuild.write_text(content)
        info = extract_package_info(apkbuild)
        assert info is not None
        assert info.pkgname_python == "foo"


def test_missing_version_returns_none():
    content = """pkgname=foo
"""
    with tempfile.TemporaryDirectory() as tmp:
        apkbuild = Path(tmp) / "APKBUILD"
        apkbuild.write_text(content)
        info = extract_package_info(apkbuild)
        assert info is None
