from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path

from sqlalchemy import (
    DateTime, ForeignKey, Integer, String, Text, UniqueConstraint, create_engine, delete, select,
)
from sqlalchemy.engine import Engine
from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column, relationship

from .extract import extract

MAX_BODY_CHARS = 4000


class Base(DeclarativeBase):
    pass


class Post(Base):
    __tablename__ = "posts"

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    source: Mapped[str] = mapped_column(String(64), index=True)
    title: Mapped[str] = mapped_column(Text)
    body: Mapped[str] = mapped_column(Text, default="")
    url: Mapped[str] = mapped_column(Text, default="")
    score: Mapped[int] = mapped_column(Integer, default=0)
    num_comments: Mapped[int] = mapped_column(Integer, default=0)
    created_at: Mapped[datetime] = mapped_column(DateTime, index=True)
    fetched_at: Mapped[datetime] = mapped_column(DateTime)

    mentions: Mapped[list["Mention"]] = relationship(back_populates="post", cascade="all, delete-orphan")


class Mention(Base):
    __tablename__ = "mentions"
    __table_args__ = (UniqueConstraint("post_id", "category", "term"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    post_id: Mapped[str] = mapped_column(ForeignKey("posts.id", ondelete="CASCADE"), index=True)
    category: Mapped[str] = mapped_column(String(16), index=True)
    term: Mapped[str] = mapped_column(String(64), index=True)

    post: Mapped[Post] = relationship(back_populates="mentions")


@dataclass(frozen=True)
class RawPost:
    id: str
    source: str
    title: str
    body: str
    url: str
    score: int
    num_comments: int
    created_at: datetime  # naive UTC


def utcnow() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


def connect(db_url: str) -> Engine:
    if db_url.startswith("sqlite:///") and db_url != "sqlite:///:memory:":
        Path(db_url.removeprefix("sqlite:///")).parent.mkdir(parents=True, exist_ok=True)
    engine = create_engine(db_url)
    Base.metadata.create_all(engine)
    return engine


def upsert_posts(session: Session, posts: list[RawPost]) -> int:
    """Insert new posts with their mentions; refresh engagement on known ones. Returns new count."""
    if not posts:
        return 0
    by_id = {post.id: post for post in posts}
    existing = {p.id: p for p in session.scalars(select(Post).where(Post.id.in_(by_id)))}
    now = utcnow()
    for raw in by_id.values():
        known = existing.get(raw.id)
        if known:
            known.score, known.num_comments, known.fetched_at = raw.score, raw.num_comments, now
            continue
        post = Post(
            id=raw.id, source=raw.source, title=raw.title, body=raw.body[:MAX_BODY_CHARS], url=raw.url,
            score=raw.score, num_comments=raw.num_comments, created_at=raw.created_at, fetched_at=now,
        )
        post.mentions = [
            Mention(category=category, term=term)
            for category, term in sorted(extract(f"{raw.title}\n{raw.body}"))
        ]
        session.add(post)
    session.commit()
    return len(by_id) - len(existing)


def prune(session: Session, older_than: datetime) -> int:
    stale = select(Post.id).where(Post.created_at < older_than)
    session.execute(delete(Mention).where(Mention.post_id.in_(stale)))
    removed = session.execute(delete(Post).where(Post.created_at < older_than)).rowcount
    session.commit()
    return removed
