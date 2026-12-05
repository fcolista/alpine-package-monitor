"""Configuration loading for alpine-package-monitor."""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import yaml

DEFAULT_CONFIG_PATH = (
    Path(os.environ.get("XDG_CONFIG_HOME", str(Path.home() / ".config")))
    / "alpine-package-monitor"
    / "config.yaml"
)


@dataclass
class AppConfig:
    """Application configuration loaded from YAML and overridden by env/CLI."""

    aports_repo_url: str
    aports_dir: str
    maintainer: str
    release_monitoring_api_url: str
    api_key: str
    distribution: str
    check_interval_days: int = 0
    version_history_file: str = "version_history.yaml"
    telegram_bot_token: str | None = None
    telegram_chat_id: str | None = None

    @classmethod
    def from_file(cls, path: str | Path | None = None) -> AppConfig:
        """Load configuration from a YAML file.

        Raises SystemExit if the file is missing or invalid.
        """
        config_path = Path(path) if path else DEFAULT_CONFIG_PATH

        if not config_path.exists():
            raise SystemExit(
                f"Configuration file not found: {config_path}\n"
                "Copy config.yaml.example to that location and edit it."
            )

        with open(config_path, "r", encoding="utf-8") as f:
            raw: dict[str, Any] = yaml.safe_load(f) or {}

        return cls.from_dict(raw)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> AppConfig:
        """Build an AppConfig from a dictionary, applying env overrides."""

        def _get(key: str, default: Any = None) -> Any:
            env_key = f"APM_{key.upper()}"
            if env_key in os.environ:
                return os.environ[env_key]
            return data.get(key, default)

        return cls(
            aports_repo_url=_get("aports_repo_url"),
            aports_dir=_get("aports_dir"),
            maintainer=_get("maintainer"),
            release_monitoring_api_url=_get("release_monitoring_api_url"),
            api_key=_get("api_key"),
            distribution=_get("distribution", "alpine"),
            check_interval_days=int(_get("check_interval_days", 0)),
            version_history_file=_get("version_history_file", "version_history.yaml"),
            telegram_bot_token=_get("telegram_bot_token"),
            telegram_chat_id=_get("telegram_chat_id"),
        )

    def validate(self) -> list[str]:
        """Return a list of missing/invalid configuration keys."""
        errors: list[str] = []
        if not self.aports_repo_url:
            errors.append("aports_repo_url")
        if not self.aports_dir:
            errors.append("aports_dir")
        if not self.maintainer:
            errors.append("maintainer")
        if not self.release_monitoring_api_url:
            errors.append("release_monitoring_api_url")
        if not self.api_key:
            errors.append("api_key")
        return errors
