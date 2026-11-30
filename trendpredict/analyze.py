"""Turn raw readings into outfit hypotheses.

A hypothesis is the garment words that showed up most often. It is not a
forecast, and this module will not emit an accuracy field.
"""

from __future__ import annotations

NOT_USED = (
    {
        "name": "Hemline index",
        "evidence": "folklore",
        "why": "A 2010 archive study did not hold up in a later Google Trends test, and the author has called it an urban legend.",
    },
    {
        "name": "Lipstick index as a clothing signal",
        "evidence": "folklore",
        "why": "Scanner data supports a cosmetics shift in recessions. That is not an apparel silhouette.",
    },
    {
        "name": "Men's underwear index",
        "evidence": "folklore",
        "why": "An anecdote about the economy, not about style.",
    },
    {
        "name": "Twenty-year fashion cycle",
        "evidence": "folklore",
        "why": "Color archives have not shown a stable repeating cycle.",
    },
    {
        "name": "Pantone Color of the Year as a cause",
        "evidence": "folklore",
        "why": "Vogue garment colors did not follow the cards in the forecast year or the year after.",
    },
)

_FORBIDDEN = {
    "accuracy",
    "prediction_accuracy",
    "accuracy_pct",
    "confidence",
    "confidence_score",
}

# Display order follows the evidence note: strongest operational reading first.
RANK = {
    "social_and_runway_images": 10,
    "weather_category_timing": 30,
    "fiber_and_farmer": 50,
    "labor_and_country": 70,
    "community_language": 90,
    "fashion_websites": 100,
    "apparel_and_luxury_markets": 120,
}


def assert_no_accuracy(payload) -> None:
    found: list[str] = []
    _walk(payload, found)
    if found:
        names = ", ".join(sorted(set(found)))
        raise RuntimeError(f"refusing to emit forecast-accuracy fields: {names}")


def _walk(node, found: list[str]) -> None:
    if isinstance(node, dict):
        for key, value in node.items():
            if str(key).lower() in _FORBIDDEN:
                found.append(str(key))
            _walk(value, found)
    elif isinstance(node, list):
        for item in node:
            _walk(item, found)


def collect_term_counts(signals: list[dict]) -> dict[str, dict[str, int]]:
    merged: dict[str, dict[str, int]] = {}
    for signal in signals:
        counts = (signal.get("reading") or {}).get("term_counts") or {}
        if not isinstance(counts, dict):
            continue
        for group, terms in counts.items():
            if not isinstance(terms, dict):
                continue
            bucket = merged.setdefault(str(group), {})
            for term, count in terms.items():
                if isinstance(count, int) and count > 0:
                    bucket[str(term)] = bucket.get(str(term), 0) + count
    return merged


def build_hypotheses(signals: list[dict]) -> list[dict]:
    counts = collect_term_counts(signals)
    garments = _top(counts.get("garment") or {}, 3)
    colors = _top(counts.get("color") or {}, 2)
    fibers = _top(counts.get("fiber") or {}, 3)
    aesthetics = _top(counts.get("aesthetic") or {}, 2)
    hypotheses = []
    for name, mentions in garments:
        hypotheses.append(
            {
                "hero_piece": name,
                "mentions": mentions,
                "colors": [color for color, _count in colors],
                "fibers": [fiber for fiber, _count in fibers],
                "aesthetics": [name for name, _count in aesthetics],
                "status": "named in this run's public text",
                "basis": (
                    "Count of a fixed word list across image titles, community posts, "
                    "and editorial headlines plus article summaries in this run. Not a sales forecast."
                ),
            }
        )
    return hypotheses


def _top(terms: dict[str, int], limit: int) -> list[tuple[str, int]]:
    ranked = sorted(terms.items(), key=lambda item: (-item[1], item[0]))
    return ranked[:limit]


def order_signals(signals: list[dict]) -> list[dict]:
    return sorted(signals, key=lambda signal: (RANK.get(signal.get("id"), 500), signal.get("id") or ""))
