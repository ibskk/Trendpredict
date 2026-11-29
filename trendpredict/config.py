from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

DEFAULT_SUBREDDITS = (
    "streetwear",
    "malefashionadvice",
    "femalefashionadvice",
    "fashion",
    "malefashion",
    "frugalmalefashion",
    "frugalfemalefashion",
    "rawdenim",
    "goodyearwelt",
    "womensstreetwear",
    "OUTFITS",
    "techwearclothing",
)

# "top:month" backfills the baseline window on a fresh database; "new" keeps the recent window current.
DEFAULT_LISTINGS = ("new", "top:month")


def _csv(value: str | None, default: tuple[str, ...]) -> tuple[str, ...]:
    if not value:
        return default
    return tuple(part.strip() for part in value.split(",") if part.strip())


@dataclass(frozen=True)
class Settings:
    root: Path = Path(".")
    db_url: str = "sqlite:///data/trendpredict.db"
    subreddits: tuple[str, ...] = DEFAULT_SUBREDDITS
    listings: tuple[str, ...] = DEFAULT_LISTINGS
    posts_per_listing: int = 300
    retention_days: int = 90
    window_days: int = 7
    baseline_days: int = 28
    min_mentions: int = 3
    reddit_client_id: str | None = None
    reddit_client_secret: str | None = None
    reddit_user_agent: str = "trendpredict/0.2 (fashion trend research)"
    openai_api_key: str | None = None
    image_model: str = "gpt-image-1"
    image_size: str = "1024x1024"

    @property
    def data_dir(self) -> Path:
        return self.root / "data"

    @property
    def snapshot_dir(self) -> Path:
        return self.data_dir / "snapshots"

    @property
    def latest_path(self) -> Path:
        return self.data_dir / "latest.json"

    @property
    def asset_dir(self) -> Path:
        return self.root / "assets" / "outfits"

    @property
    def site_path(self) -> Path:
        return self.root / "index.html"

    @classmethod
    def from_env(cls, root: Path | str = ".") -> "Settings":
        env = os.environ.get
        return cls(
            root=Path(root),
            db_url=env("TRENDPREDICT_DB_URL") or f"sqlite:///{Path(root) / 'data' / 'trendpredict.db'}",
            subreddits=_csv(env("TRENDPREDICT_SUBREDDITS"), DEFAULT_SUBREDDITS),
            listings=_csv(env("TRENDPREDICT_LISTINGS"), DEFAULT_LISTINGS),
            posts_per_listing=int(env("TRENDPREDICT_POSTS_PER_LISTING", cls.posts_per_listing)),
            retention_days=int(env("TRENDPREDICT_RETENTION_DAYS", cls.retention_days)),
            reddit_client_id=env("REDDIT_CLIENT_ID") or None,
            reddit_client_secret=env("REDDIT_CLIENT_SECRET") or None,
            reddit_user_agent=env("REDDIT_USER_AGENT", cls.reddit_user_agent),
            openai_api_key=env("OPENAI_API_KEY") or None,
            image_model=env("TRENDPREDICT_IMAGE_MODEL", cls.image_model),
            image_size=env("TRENDPREDICT_IMAGE_SIZE", cls.image_size),
        )
