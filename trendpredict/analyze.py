"""Trend scoring.

A term's trend is measured as the share of posts mentioning it in the recent window versus
the baseline window just before it. Shares, not raw counts, so that collecting more posts on
one day does not read as a trend.
"""

from __future__ import annotations

import math
from collections import Counter, defaultdict
from dataclasses import asdict, dataclass, field
from datetime import datetime, timedelta

from sqlalchemy import select
from sqlalchemy.orm import Session

from .db import Mention, Post

HISTORY_WEEKS = 8
# Posts added to each window's denominator so a term seen in 2 of 10 posts does not outrank one seen in 200 of 1,000.
SMOOTHING_POSTS = 50
# Below this many baseline posts there is nothing to compare against; terms are reported as "tracking".
MIN_BASELINE_POSTS = 100

STATUSES = ("emerging", "rising", "core", "stable", "declining", "tracking")


@dataclass
class TermTrend:
    category: str
    term: str
    recent: int
    baseline: int
    recent_share: float
    baseline_share: float
    growth: float | None
    engagement: float
    score: float
    status: str
    weekly_share: list[float]

    def to_dict(self) -> dict:
        return asdict(self)


@dataclass
class Corpus:
    """Recent-window posts, reduced to the terms each one mentions."""

    as_of: datetime
    window_start: datetime
    baseline_start: datetime
    recent_posts: int
    baseline_posts: int
    sources: dict[str, int]
    post_terms: dict[str, set[tuple[str, str]]] = field(default_factory=dict)


def classify(growth: float | None, recent_share: float) -> str:
    if growth is None:
        return "tracking"
    if growth >= 2.0 and recent_share < 0.03:
        return "emerging"
    if growth >= 1.25:
        return "rising"
    if growth <= 0.8:
        return "declining"
    if recent_share >= 0.05:
        return "core"
    return "stable"


def trend_score(recent: int, growth: float | None, engagement: float) -> float:
    momentum = 1.0 if growth is None else 1.0 + max(-1.0, min(3.0, math.log2(growth)))
    return round(math.log1p(recent) * momentum * (1.0 + 0.1 * engagement), 4)


def analyze(session: Session, as_of: datetime, window_days: int = 7, baseline_days: int = 28,
            min_mentions: int = 3) -> tuple[dict[str, list[TermTrend]], Corpus]:
    window_start = as_of - timedelta(days=window_days)
    baseline_start = window_start - timedelta(days=baseline_days)
    history_start = min(baseline_start, as_of - timedelta(weeks=HISTORY_WEEKS))

    posts = session.execute(
        select(Post.id, Post.source, Post.created_at, Post.score, Post.num_comments)
        .where(Post.created_at >= history_start, Post.created_at <= as_of)
    ).all()
    mentions = session.execute(
        select(Mention.post_id, Mention.category, Mention.term)
        .join(Post).where(Post.created_at >= history_start, Post.created_at <= as_of)
    ).all()

    def week_index(ts: datetime) -> int | None:
        idx = HISTORY_WEEKS - 1 - int((as_of - ts).total_seconds() // (7 * 86400))
        return idx if 0 <= idx < HISTORY_WEEKS else None

    post_info = {}
    recent_ids, baseline_ids = set(), set()
    week_totals = [0] * HISTORY_WEEKS
    sources: Counter[str] = Counter()
    for pid, source, created, score, comments in posts:
        post_info[pid] = (created, math.log1p(max(score, 0) + max(comments, 0)))
        if created >= window_start:
            recent_ids.add(pid)
            sources[source] += 1
        elif created >= baseline_start:
            baseline_ids.add(pid)
        if (w := week_index(created)) is not None:
            week_totals[w] += 1

    corpus = Corpus(as_of, window_start, baseline_start, len(recent_ids), len(baseline_ids), dict(sources))
    recent_counts: Counter[tuple[str, str]] = Counter()
    baseline_counts: Counter[tuple[str, str]] = Counter()
    engagement_sum: defaultdict[tuple[str, str], float] = defaultdict(float)
    weekly: defaultdict[tuple[str, str], list[int]] = defaultdict(lambda: [0] * HISTORY_WEEKS)

    for pid, category, term in mentions:
        key = (category, term)
        created, engagement = post_info[pid]
        if pid in recent_ids:
            recent_counts[key] += 1
            engagement_sum[key] += engagement
            corpus.post_terms.setdefault(pid, set()).add(key)
        elif pid in baseline_ids:
            baseline_counts[key] += 1
        if (w := week_index(created)) is not None:
            weekly[key][w] += 1

    n_recent, n_base = len(recent_ids), len(baseline_ids)
    trends: dict[str, list[TermTrend]] = defaultdict(list)
    for key, recent in recent_counts.items():
        if recent < min_mentions:
            continue
        base = baseline_counts.get(key, 0)
        share_r = (recent + 1) / (n_recent + SMOOTHING_POSTS)
        share_b = (base + 1) / (n_base + SMOOTHING_POSTS)
        growth = round(share_r / share_b, 3) if n_base >= MIN_BASELINE_POSTS else None
        raw_share = recent / n_recent
        engagement = round(engagement_sum[key] / recent, 3)
        trends[key[0]].append(TermTrend(
            category=key[0], term=key[1], recent=recent, baseline=base,
            recent_share=round(raw_share, 4), baseline_share=round(base / n_base, 4) if n_base else 0.0,
            growth=growth, engagement=engagement, score=trend_score(recent, growth, engagement),
            status=classify(growth, raw_share),
            weekly_share=[round(c / t, 4) if t else 0.0 for c, t in zip(weekly[key], week_totals)],
        ))
    for items in trends.values():
        items.sort(key=lambda t: (-t.score, t.term))
    return dict(trends), corpus
