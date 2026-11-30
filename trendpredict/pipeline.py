"""Run every collector and write a report with no accuracy claim."""

from __future__ import annotations

import os

from trendpredict.analyze import NOT_USED, assert_no_accuracy, build_hypotheses, order_signals
from trendpredict.signals import utc_now
from trendpredict.sources import comments, countries, fibers, images, markets, weather, websites

COLLECTORS = (
    images.collect,
    weather.collect,
    fibers.collect,
    countries.collect,
    comments.collect,
    websites.collect,
    markets.collect,
)

DISCLAIMER = (
    "Observations from public sources, ranked by the kind of evidence behind each "
    "signal. Sample rows are fixtures used when a feed is blocked or a key is unset. "
    "This file does not contain a prediction accuracy."
)


def offline_from_env() -> bool:
    return os.environ.get("TRENDPREDICT_OFFLINE", "").strip() == "1"


def run(offline: bool | None = None) -> dict:
    if offline is None:
        offline = offline_from_env()
    signals = [collector(offline=offline) for collector in COLLECTORS]
    report = {
        "generated_at": utc_now(),
        "disclaimer": DISCLAIMER,
        "signals": order_signals(signals),
        "hypotheses": build_hypotheses(signals),
        "not_used": list(NOT_USED),
    }
    assert_no_accuracy(report)
    return report
