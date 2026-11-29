from __future__ import annotations

import json
import logging
import time
from datetime import datetime, timezone
from pathlib import Path

import requests

from .db import RawPost

log = logging.getLogger(__name__)

TOKEN_URL = "https://www.reddit.com/api/v1/access_token"
OAUTH_BASE = "https://oauth.reddit.com"
PUBLIC_BASE = "https://www.reddit.com"
PAGE_SIZE = 100
MAX_RETRIES = 4


class CollectError(RuntimeError):
    pass


def _to_utc_naive(epoch: float) -> datetime:
    return datetime.fromtimestamp(epoch, tz=timezone.utc).replace(tzinfo=None)


def parse_listing(payload: dict) -> tuple[list[RawPost], str | None]:
    posts = []
    for child in payload.get("data", {}).get("children", []):
        d = child.get("data", {})
        if child.get("kind") != "t3" or d.get("stickied") or d.get("over_18"):
            continue
        posts.append(RawPost(
            id=f"reddit_{d['id']}",
            source=f"r/{d.get('subreddit', '')}",
            title=d.get("title", ""),
            body=d.get("selftext", "") or "",
            url=PUBLIC_BASE + d.get("permalink", ""),
            score=int(d.get("score", 0)),
            num_comments=int(d.get("num_comments", 0)),
            created_at=_to_utc_naive(d["created_utc"]),
        ))
    return posts, payload.get("data", {}).get("after")


class RedditClient:
    """Reddit listing reader. Uses app-only OAuth when credentials are set, the public JSON endpoints otherwise."""

    def __init__(self, user_agent: str, client_id: str | None = None, client_secret: str | None = None,
                 session: requests.Session | None = None, pause: float = 1.0):
        self.http = session or requests.Session()
        self.http.headers["User-Agent"] = user_agent
        self.client_id, self.client_secret = client_id, client_secret
        self.pause = pause
        self._token: str | None = None
        self._token_expires = 0.0

    @property
    def authenticated(self) -> bool:
        return bool(self.client_id and self.client_secret)

    def _auth_header(self) -> dict[str, str]:
        if not self.authenticated:
            return {}
        if not self._token or time.time() >= self._token_expires:
            resp = self.http.post(TOKEN_URL, auth=(self.client_id, self.client_secret),
                                  data={"grant_type": "client_credentials"}, timeout=30)
            if resp.status_code != 200:
                raise CollectError(f"Reddit token request failed: HTTP {resp.status_code}")
            body = resp.json()
            self._token = body["access_token"]
            self._token_expires = time.time() + int(body.get("expires_in", 3600)) - 60
        return {"Authorization": f"bearer {self._token}"}

    def _get(self, path: str, params: dict) -> dict:
        base, suffix = (OAUTH_BASE, "") if self.authenticated else (PUBLIC_BASE, ".json")
        for attempt in range(MAX_RETRIES):
            resp = self.http.get(f"{base}{path}{suffix}", params=params, headers=self._auth_header(), timeout=30)
            if resp.status_code == 200:
                return resp.json()
            if resp.status_code in (429, 500, 502, 503, 504):
                wait = float(resp.headers.get("Retry-After", 2 ** (attempt + 1)))
                log.warning("Reddit HTTP %s on %s, retrying in %.0fs", resp.status_code, path, wait)
                time.sleep(wait)
                continue
            raise CollectError(f"Reddit HTTP {resp.status_code} on {path}")
        raise CollectError(f"Reddit kept failing on {path} after {MAX_RETRIES} attempts")

    def fetch(self, subreddit: str, listing: str = "new", max_posts: int = 300) -> list[RawPost]:
        """listing is "new", "hot", "rising" or "top:<hour|day|week|month|year|all>"."""
        kind, _, period = listing.partition(":")
        params: dict = {"limit": PAGE_SIZE, "raw_json": 1}
        if kind == "top":
            params["t"] = period or "week"
        posts: list[RawPost] = []
        after = None
        while len(posts) < max_posts:
            if after:
                params["after"] = after
            page, after = parse_listing(self._get(f"/r/{subreddit}/{kind}", params))
            posts.extend(page)
            if not after:
                break
            time.sleep(self.pause)
        return posts[:max_posts]


def load_jsonl(path: Path) -> list[RawPost]:
    """Import posts from any source. One JSON object per line:
    {"id", "source", "title", "body"?, "url"?, "score"?, "num_comments"?, "created_at": ISO-8601 or epoch}
    """
    posts = []
    with path.open(encoding="utf-8") as fh:
        for line_no, line in enumerate(fh, 1):
            if not line.strip():
                continue
            try:
                row = json.loads(line)
                created = row["created_at"]
                if isinstance(created, (int, float)):
                    created_at = _to_utc_naive(created)
                else:
                    parsed = datetime.fromisoformat(created.replace("Z", "+00:00"))
                    created_at = parsed.astimezone(timezone.utc).replace(tzinfo=None) if parsed.tzinfo else parsed
                posts.append(RawPost(
                    id=str(row["id"]), source=row["source"], title=row["title"], body=row.get("body", ""),
                    url=row.get("url", ""), score=int(row.get("score", 0)),
                    num_comments=int(row.get("num_comments", 0)), created_at=created_at,
                ))
            except (KeyError, ValueError, TypeError) as exc:
                raise CollectError(f"{path}:{line_no}: invalid record ({exc})") from exc
    return posts
