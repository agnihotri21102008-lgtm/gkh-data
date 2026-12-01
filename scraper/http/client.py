"""Resilient HTTP client with rate limiting, retries, robots check, and caching."""

from __future__ import annotations

import logging
import time
import requests

from scraper.config import (
    DEFAULT_MAX_RETRIES,
    DEFAULT_RATE_LIMIT_RPS,
    DEFAULT_TIMEOUT_SECS,
    USER_AGENT,
)
from scraper.http.cache import DiskCache
from scraper.http.rate_limiter import RateLimiter
from scraper.http.robots import RobotsChecker

logger = logging.getLogger("gkh.http")


class CaptchaDetectedError(RuntimeError):
    """Raised if an upstream page contains a captcha gate."""


class PoliteHttpClient:
    """Rate-limited HTTP client honoring robots.txt and caching responses."""

    def __init__(
        self,
        rate_limit_rps: float = DEFAULT_RATE_LIMIT_RPS,
        use_cache: bool = True,
        timeout: int = DEFAULT_TIMEOUT_SECS,
        max_retries: int = DEFAULT_MAX_RETRIES,
    ) -> None:
        self.session = requests.Session()
        self.session.headers.update({
            "User-Agent": USER_AGENT,
            "Accept-Encoding": "identity",
        })
        self.rate_limiter = RateLimiter(rate_limit_rps)
        self.robots = RobotsChecker(self.session)
        self.cache = DiskCache() if use_cache else None
        self.timeout = timeout
        self.max_retries = max_retries

    @staticmethod
    def _has_captcha(text: str) -> bool:
        low = text.lower()
        return any(tok in low for tok in ("txtcaptcha", "imgcaptcha", "g-recaptcha", "h-captcha"))

    def get(
        self,
        url: str,
        *,
        headers: dict[str, str] | None = None,
        cache_key: str | None = None,
        max_age_seconds: int | None = None,
        check_captcha: bool = True,
    ) -> str:
        if self.cache and cache_key:
            cached = self.cache.get(cache_key, max_age_seconds=max_age_seconds)
            if cached is not None:
                return cached

        if not self.robots.can_fetch(url):
            raise PermissionError(f"Blocked by robots.txt: {url}")

        last_err: Exception | None = None
        for attempt in range(self.max_retries):
            self.rate_limiter.wait()
            try:
                resp = self.session.get(url, headers=headers, timeout=self.timeout)
                resp.raise_for_status()
                text = resp.text
                if check_captcha and self._has_captcha(text):
                    raise CaptchaDetectedError(f"Captcha detected on {url}")
                if self.cache and cache_key:
                    self.cache.set(cache_key, text, url)
                return text
            except CaptchaDetectedError:
                raise
            except requests.RequestException as exc:
                last_err = exc
                wait_s = 2 ** attempt
                logger.warning("GET %s failed (attempt %d/%d): %s", url, attempt + 1, self.max_retries, exc)
                if attempt + 1 < self.max_retries:
                    time.sleep(wait_s)
        raise RuntimeError(f"GET {url} failed after {self.max_retries} attempts: {last_err}")

    def post(
        self,
        url: str,
        data: dict[str, str],
        *,
        headers: dict[str, str] | None = None,
        check_captcha: bool = True,
    ) -> str:
        if not self.robots.can_fetch(url):
            raise PermissionError(f"Blocked by robots.txt: {url}")

        last_err: Exception | None = None
        for attempt in range(self.max_retries):
            self.rate_limiter.wait()
            try:
                resp = self.session.post(url, data=data, headers=headers, timeout=self.timeout)
                resp.raise_for_status()
                text = resp.text
                if check_captcha and self._has_captcha(text):
                    raise CaptchaDetectedError(f"Captcha detected on {url}")
                return text
            except CaptchaDetectedError:
                raise
            except requests.RequestException as exc:
                last_err = exc
                wait_s = 2 ** attempt
                logger.warning("POST %s failed (attempt %d/%d): %s", url, attempt + 1, self.max_retries, exc)
                if attempt + 1 < self.max_retries:
                    time.sleep(wait_s)
        raise RuntimeError(f"POST {url} failed after {self.max_retries} attempts: {last_err}")
