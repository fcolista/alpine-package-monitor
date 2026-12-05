"""Asynchronous client for release-monitoring.org API with retries."""

from __future__ import annotations

import asyncio
import logging
from typing import Self

import aiohttp

logger = logging.getLogger(__name__)


class ReleaseMonitoringClient:
    """Client for the release-monitoring.org v2 API."""

    def __init__(
        self,
        api_url: str,
        api_key: str,
        distribution: str = "alpine",
        timeout: int = 30,
        max_retries: int = 3,
        retry_backoff: float = 1.5,
        concurrency_limit: int = 10,
    ) -> None:
        self.api_url = api_url.rstrip("/")
        self.api_key = api_key
        self.distribution = distribution
        self.timeout = timeout
        self.max_retries = max_retries
        self.retry_backoff = retry_backoff
        self._semaphore = asyncio.Semaphore(concurrency_limit)
        self._session: aiohttp.ClientSession | None = None

    async def __aenter__(self) -> Self:
        timeout = aiohttp.ClientTimeout(total=self.timeout)
        headers = {"Authorization": f"Bearer {self.api_key}"}
        self._session = aiohttp.ClientSession(timeout=timeout, headers=headers)
        return self

    async def __aexit__(self, *args: object) -> None:
        if self._session:
            await self._session.close()
            self._session = None

    async def get_latest_version(self, package_name: str) -> str | None:
        """Return the latest stable version for a package, or None."""
        if not self._session:
            raise RuntimeError("Client session not initialized")

        params = {"name": package_name, "distribution": self.distribution}

        for attempt in range(1, self.max_retries + 1):
            async with self._semaphore:
                try:
                    async with self._session.get(
                        self.api_url, params=params
                    ) as response:
                        if response.status == 200:
                            data = await response.json()
                            items = data.get("items", [])
                            if items:
                                project = items[0]
                                stable = project.get("stable_versions", [])
                                if stable:
                                    return str(stable[0])
                            return None
                        if response.status in (429, 500, 502, 503, 504):
                            wait = self.retry_backoff**attempt
                            logger.warning(
                                "API returned %s for %s, retrying in %.1fs",
                                response.status,
                                package_name,
                                wait,
                            )
                            await asyncio.sleep(wait)
                            continue
                        logger.error(
                            "API error %s for %s", response.status, package_name
                        )
                        return None
                except asyncio.TimeoutError:
                    wait = self.retry_backoff**attempt
                    logger.warning(
                        "Timeout fetching %s, retrying in %.1fs",
                        package_name,
                        wait,
                    )
                    await asyncio.sleep(wait)
                except aiohttp.ClientError as exc:
                    logger.error("Client error fetching %s: %s", package_name, exc)
                    return None

        logger.error("Giving up on %s after %d retries", package_name, self.max_retries)
        return None
