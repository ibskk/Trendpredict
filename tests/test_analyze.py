from trendpredict.analyze import analyze, classify
from conftest import AS_OF


def by_term(trends, category):
    return {t.term: t for t in trends[category]}


def test_surging_item_ranks_first_and_is_rising(seeded):
    trends, corpus = analyze(seeded, AS_OF)
    assert corpus.recent_posts == 100 and corpus.baseline_posts == 155
    items = by_term(trends, "item")
    assert trends["item"][0].term == "barn jacket"
    assert items["barn jacket"].status in ("emerging", "rising")
    assert items["barn jacket"].growth > 4
    assert items["jeans"].status == "declining"
    assert len(items["barn jacket"].weekly_share) == 8


def test_no_baseline_reports_tracking(seeded):
    trends, _ = analyze(seeded, AS_OF, window_days=7, baseline_days=0)
    assert {t.status for ts in trends.values() for t in ts} == {"tracking"}


def test_min_mentions_filters(seeded):
    trends, _ = analyze(seeded, AS_OF, min_mentions=35)
    assert set(by_term(trends, "item")) == {"t-shirt", "jeans", "sneakers"}


def test_classify_thresholds():
    assert classify(None, 0.5) == "tracking"
    assert classify(3.0, 0.01) == "emerging"
    assert classify(3.0, 0.2) == "rising"
    assert classify(0.5, 0.2) == "declining"
    assert classify(1.0, 0.2) == "core"
    assert classify(1.0, 0.01) == "stable"
