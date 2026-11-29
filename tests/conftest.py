from datetime import datetime, timedelta

import pytest
from sqlalchemy.orm import Session

from trendpredict import db

AS_OF = datetime(2026, 11, 29, 12, 0, 0)


def make_post(i: int, title: str, days_ago: float, score: int = 10, source: str = "r/test") -> db.RawPost:
    return db.RawPost(id=f"p{i}", source=source, title=title, body="", url="", score=score,
                      num_comments=2, created_at=AS_OF - timedelta(days=days_ago))


@pytest.fixture
def session():
    engine = db.connect("sqlite:///:memory:")
    with Session(engine) as s:
        yield s


@pytest.fixture
def seeded(session):
    """Baseline (8-35 days ago): jeans dominate. Recent (0-7 days): barn jackets surge."""
    posts, i = [], 0
    for n in range(150):
        posts.append(make_post(i, "black t-shirt and jeans with sneakers", 8 + (n % 27))); i += 1
    for n in range(5):
        posts.append(make_post(i, "olive barn jacket", 8 + n)); i += 1
    for n in range(40):
        posts.append(make_post(i, "black t-shirt and jeans with sneakers", n % 7)); i += 1
    for n in range(30):
        shoes = ", loafers" if n < 15 else ""
        posts.append(make_post(i, f"olive barn jacket in waxed canvas{shoes}, workwear", n % 7, score=200)); i += 1
    for n in range(30):
        posts.append(make_post(i, "grey hoodie, cargo pants", n % 7)); i += 1
    db.upsert_posts(session, posts)
    return session
