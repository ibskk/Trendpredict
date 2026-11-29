from datetime import timedelta

from sqlalchemy import func, select

from trendpredict import db
from conftest import AS_OF, make_post


def test_upsert_counts_new_and_refreshes_engagement(session):
    assert db.upsert_posts(session, [make_post(1, "jeans", 1), make_post(2, "loafers", 1)]) == 2
    assert db.upsert_posts(session, [make_post(1, "jeans", 1, score=99), make_post(3, "tote", 1)]) == 1
    assert session.get(db.Post, "p1").score == 99
    assert session.scalar(select(func.count()).select_from(db.Mention)) == 3


def test_prune_removes_posts_and_mentions(session):
    db.upsert_posts(session, [make_post(1, "jeans", 100), make_post(2, "loafers", 1)])
    assert db.prune(session, AS_OF - timedelta(days=90)) == 1
    assert session.scalar(select(func.count()).select_from(db.Mention)) == 1
