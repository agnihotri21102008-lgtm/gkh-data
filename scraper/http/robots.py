"""robots.txt compliance checker."""

from __future__ import annotations

from urllib.parse import urlparse
from urllib.robotparser import RobotFileParser
import logging
import requests

from scraper.config import USER_AGENT

logger = logging.getLogger("gkh.robots")


class RobotsChecker:
    """Caches robots.txt per host and checks URL allowance."""

    def __init__(self, session: requests.Session | None = None) -> None:
        self._session = session or requests.Session()
        self._parsers: dict[str, RobotFileParser | None] = {}

    def can_fetch(self, url: str) -> bool:
        parsed = urlparse(url)
        origin = f"{parsed.scheme}://{parsed.netloc}"
        if origin not in self._parsers:
            robots_url = f"{origin}/robots.txt"
            rp = RobotFileParser()
            try:
                resp = self._session.get(
                    robots_url,
                    headers={"User-Agent": USER_AGENT},
                    timeout=10,
                )
                if resp.status_code == 200:
                    rp.parse(resp.text.splitlines())
                    self._parsers[origin] = rp
                else:
                    # 404/403 on robots.txt -> no explicit disallow rules
                    self._parsers[origin] = None
            except requests.RequestException as exc:
                logger.debug("robots.txt unavailable for %s: %s", origin, exc)
                self._parsers[origin] = None

        parser = self._parsers[origin]
        if parser is None:
            return True
        return parser.can_fetch(USER_AGENT, url)
