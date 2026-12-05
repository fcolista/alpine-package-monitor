"""Version history persistence (YAML)."""

from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import yaml


class VersionHistory:
    """Load and save package check history to a YAML file."""

    def __init__(self, path: str | Path) -> None:
        self.path = Path(path)
        self._data: dict[str, dict[str, Any]] = {}

    def load(self) -> dict[str, dict[str, Any]]:
        """Load history from disk, returning an empty dict on failure."""
        if not self.path.exists():
            return {}
        try:
            with open(self.path, "r", encoding="utf-8") as f:
                data = yaml.safe_load(f) or {}
            if not isinstance(data, dict):
                return {}
            self._data = data
            return data
        except yaml.YAMLError:
            return {}

    def save(self) -> None:
        """Persist the current history to disk."""
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with open(self.path, "w", encoding="utf-8") as f:
            yaml.dump(self._data, f, default_flow_style=False, sort_keys=True)

    def get(self, package: str) -> dict[str, Any]:
        """Return the history entry for a package (empty dict if none)."""
        return self._data.get(package, {})

    def update(
        self,
        package: str,
        current_version: str,
        latest_version: str | None = None,
    ) -> None:
        """Record a check for a package."""
        now = datetime.now(timezone.utc).isoformat()
        entry = self._data.setdefault(package, {})
        entry["last_checked"] = now
        entry["current_version"] = current_version
        if latest_version:
            entry["latest_version"] = latest_version

    def should_check(self, package: str, check_interval_days: int) -> bool:
        """Decide whether a package should be checked based on interval."""
        if check_interval_days == 0:
            return True
        if package not in self._data:
            return True
        entry = self._data[package]
        last_checked = entry.get("last_checked")
        if not last_checked:
            return True
        try:
            last_dt = datetime.fromisoformat(last_checked)
        except ValueError:
            return True
        delta = datetime.now(timezone.utc) - last_dt
        return delta.total_seconds() > check_interval_days * 86400
