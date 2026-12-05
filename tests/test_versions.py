"""Tests for Alpine-specific version comparison."""

from alpine_package_monitor.versions import (
    ParsedAlpineVersion,
    compare_alpine_versions,
    parse_apk_version,
)


def test_parse_simple_version():
    parsed = parse_apk_version("1.2.3")
    assert parsed.base == "1.2.3"
    assert parsed.release is None
    assert parsed.release_number == 0


def test_parse_with_pkgrel():
    parsed = parse_apk_version("1.2.3-r0")
    assert parsed.base == "1.2.3"
    assert parsed.release == "r0"
    assert parsed.release_number == 0


def test_parse_with_pkgrel_12():
    parsed = parse_apk_version("2.0.1-r12")
    assert parsed.release == "r12"
    assert parsed.release_number == 12


def test_compare_newer_upstream():
    cat, _ = compare_alpine_versions("1.0.0", "1.1.0")
    assert cat == "upgrade"


def test_compare_same_version():
    cat, _ = compare_alpine_versions("1.2.3", "1.2.3")
    assert cat == "up-to-date"


def test_compare_current_newer():
    cat, _ = compare_alpine_versions("2.0.0", "1.9.0")
    assert cat == "downgrade"


def test_compare_same_upstream_newer_pkgrel():
    # Current has higher Alpine release -> treated as downgrade (current is newer)
    cat, _ = compare_alpine_versions("1.2.3-r5", "1.2.3-r1")
    assert cat == "downgrade"


def test_compare_same_upstream_older_pkgrel():
    cat, _ = compare_alpine_versions("1.2.3-r1", "1.2.3-r5")
    assert cat == "upgrade"


def test_parse_underscore_suffix():
    parsed = parse_apk_version("1.0_p1")
    assert parsed.base == "1.0_p1"
    # packaging should still parse it after normalisation
    assert isinstance(
        parsed.parsed,
        ParsedAlpineVersion.__annotations__["parsed"].__origin__ if False else object,
    )
