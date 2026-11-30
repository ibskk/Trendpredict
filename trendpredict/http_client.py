"""Small HTTP helper. Secrets never live here. Callers pass full URLs."""

from __future__ import annotations

import json
import os
from urllib.error import HTTPError, URLError
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit
from urllib.request import Request, urlopen

_SECRET_PARAMS = {"api_key", "apikey", "key", "token", "access_token"}

USER_AGENT = os.environ.get(
    "TRENDPREDICT_USER_AGENT",
    "TrendPredict/0.2 (+https://github.com/ibskk/Trendpredict)",
)

_cache: dict[str, bytes] = {}


def redact_url(url: str) -> str:
    parts = urlsplit(url)
    query = []
    for name, value in parse_qsl(parts.query, keep_blank_values=True):
        if name.lower() in _SECRET_PARAMS:
            query.append((name, "REDACTED"))
        else:
            query.append((name, value))
    return urlunsplit(parts._replace(query=urlencode(query)))


class FetchError(Exception):
    def __init__(self, url: str, message: str):
        safe = redact_url(url)
        super().__init__(f"{message}: {safe}")
        self.url = safe
        self.message = message


def clear_cache() -> None:
    _cache.clear()


def env_key(name: str) -> str | None:
    value = os.environ.get(name, "").strip()
    return value or None


def _retryable(exc: Exception) -> bool:
    if isinstance(exc, HTTPError):
        return exc.code in {429, 503}
    return isinstance(exc, TimeoutError)


def fetch_bytes(url: str, timeout: float = 15, accept: str = "*/*", _retries: int = 1) -> bytes:
    cached = _cache.get(url)
    if cached is not None:
        return cached
    request = Request(
        url,
        headers={"User-Agent": USER_AGENT, "Accept": accept},
    )
    try:
        with urlopen(request, timeout=timeout) as response:
            payload = response.read()
    except HTTPError as exc:
        if _retries and _retryable(exc):
            return fetch_bytes(url, timeout=timeout, accept=accept, _retries=_retries - 1)
        raise FetchError(url, f"HTTP {exc.code}") from exc
    except (URLError, TimeoutError, OSError) as exc:
        if _retries and _retryable(exc):
            return fetch_bytes(url, timeout=timeout, accept=accept, _retries=_retries - 1)
        raise FetchError(url, exc.__class__.__name__) from exc
    _cache[url] = payload
    return payload


def fetch_json(url: str, timeout: float = 15):
    raw = fetch_bytes(url, timeout=timeout, accept="application/json")
    try:
        return json.loads(raw.decode("utf-8", errors="replace"))
    except json.JSONDecodeError as exc:
        raise FetchError(url, "response was not JSON") from exc


def fetch_text(url: str, timeout: float = 15) -> str:
    raw = fetch_bytes(url, timeout=timeout, accept="application/rss+xml, application/xml, text/xml, */*")
    return raw.decode("utf-8", errors="replace")
