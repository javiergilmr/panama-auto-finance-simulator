"""Polite HTTP client: robots.txt, one request at a time, fixed delay, bounded retries."""

import logging
import time
from collections.abc import Callable
from urllib.parse import urlsplit
from urllib.robotparser import RobotFileParser

import httpx

logger = logging.getLogger(__name__)

USER_AGENT = "panama-auto-finance-simulator/1.0 (catalog reader; low frequency)"
MAX_BACKOFF_SECONDS = 60
_RETRYABLE = {429, 500, 502, 503, 504}


class SourceError(Exception):
    """The source could not be read."""


class AccessDenied(SourceError):
    """The source refuses automated access. Never retried or worked around."""


class PoliteClient:
    def __init__(
        self,
        base_url: str,
        delay: float,
        timeout: float,
        max_attempts: int,
        transport: httpx.BaseTransport | None = None,
        sleep: Callable[[float], None] = time.sleep,
    ) -> None:
        parts = urlsplit(base_url)
        self._host = parts.hostname
        self._origin = f"{parts.scheme}://{parts.netloc}"
        self._delay = delay
        self._max_attempts = max_attempts
        self._sleep = sleep
        self._robots: RobotFileParser | None = None
        self.request_count = 0
        self._http = httpx.Client(
            headers={"User-Agent": USER_AGENT, "Accept-Language": "es-PA,es;q=0.9"},
            timeout=timeout,
            follow_redirects=True,
            transport=transport,
        )

    def __enter__(self) -> "PoliteClient":
        return self

    def __exit__(self, *_: object) -> None:
        self._http.close()

    def get(self, url: str) -> str:
        if urlsplit(url).hostname != self._host:
            raise SourceError(f"Refusing to leave the source host: {url}")
        if not self._allowed(url):
            raise AccessDenied(f"robots.txt disallows {url}")
        response = self._request(url)
        if response.status_code in (401, 403):
            raise AccessDenied(f"The source answered {response.status_code} for {url}")
        if response.status_code != 200:
            raise SourceError(f"The source answered {response.status_code} for {url}")
        if response.url.host != self._host:
            raise SourceError(f"{url} redirected to another host")
        return response.text

    def _allowed(self, url: str) -> bool:
        if self._robots is None:
            response = self._request(f"{self._origin}/robots.txt")
            # RFC 9309: 4xx means no restrictions; an unreachable file means "do not crawl".
            if response.status_code >= 500 or response.status_code == 429:
                raise SourceError("robots.txt is unavailable; not crawling")
            self._robots = RobotFileParser()
            lines = response.text.splitlines() if response.status_code == 200 else []
            self._robots.parse(lines)
            crawl_delay = self._robots.crawl_delay(USER_AGENT)
            if crawl_delay:
                self._delay = max(self._delay, float(crawl_delay))
        return self._robots.can_fetch(USER_AGENT, url)

    def _request(self, url: str) -> httpx.Response:
        for attempt in range(1, self._max_attempts + 1):
            if self.request_count:
                self._sleep(self._delay)
            self.request_count += 1
            response, error = None, None
            try:
                response = self._http.get(url)
                if response.status_code not in _RETRYABLE:
                    return response
            except httpx.HTTPError as exc:
                error = exc
            reason = f"HTTP {response.status_code}" if response is not None else repr(error)
            logger.warning("source_retry", extra={"url": url, "attempt": attempt, "reason": reason})
            if attempt < self._max_attempts:
                self._sleep(self._backoff(attempt, response))
        if response is not None:
            return response
        raise SourceError(f"Could not reach {url}: {error}") from error

    @staticmethod
    def _backoff(attempt: int, response: httpx.Response | None) -> float:
        retry_after = response.headers.get("Retry-After", "") if response is not None else ""
        wait = int(retry_after) if retry_after.isdecimal() else 2**attempt
        return min(wait, MAX_BACKOFF_SECONDS)
