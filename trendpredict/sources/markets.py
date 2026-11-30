"""Apparel, luxury, textile, and retail quotes.

Percent changes are returns over the fetched window. They are not a forecast
and they are not a style call. Published work mostly runs the other way:
consumer attention predicts luxury returns.
"""

from __future__ import annotations

from urllib.parse import quote

from trendpredict.http_client import FetchError, fetch_json
from trendpredict.samples import load_sample
from trendpredict.signals import envelope

GROUPS = {
    "apparel_brands": {
        "NKE": "Nike",
        "LULU": "Lululemon",
        "PVH": "PVH",
        "TPR": "Tapestry",
        "RL": "Ralph Lauren",
        "VFC": "VF Corp",
    },
    "luxury": {
        "MC.PA": "LVMH",
        "KER.PA": "Kering",
        "RMS.PA": "Hermes",
    },
    "textile_manufacturing": {
        "GIL": "Gildan",
    },
    "retail_basket": {
        "XRT": "SPDR S&P Retail ETF",
    },
}
NOTE = (
    "Plausible only as a coincident stress light. Cheraghali and coauthors found "
    "brand search predicts luxury stock returns, which is the reverse direction. "
    "Müller and Bleeker found macro and market series too noisy for short-term "
    "luxury revenue forecasts. A return is not a silhouette."
)


def chart_url(symbol: str) -> str:
    encoded = quote(symbol, safe="")
    return (
        "https://query1.finance.yahoo.com/v8/finance/chart/"
        f"{encoded}?interval=1d&range=6mo"
    )


def parse_chart(payload: dict, symbol: str, label: str) -> dict | None:
    result = ((payload or {}).get("chart") or {}).get("result") or []
    if not result:
        return None
    block = result[0] or {}
    meta = block.get("meta") or {}
    quote_block = ((block.get("indicators") or {}).get("quote") or [{}])[0]
    closes = [value for value in (quote_block.get("close") or []) if isinstance(value, (int, float))]
    if len(closes) < 2 or closes[0] == 0:
        return None
    change = (closes[-1] - closes[0]) / closes[0] * 100
    price = meta.get("regularMarketPrice")
    if not isinstance(price, (int, float)):
        price = closes[-1]
    return {
        "symbol": symbol,
        "label": label,
        "currency": meta.get("currency") or "",
        "price": round(float(price), 2),
        "change_pct": round(change, 2),
        "sessions": len(closes),
    }


def _group_mean(quotes: list[dict]) -> float | None:
    changes = [row["change_pct"] for row in quotes]
    if not changes:
        return None
    return round(sum(changes) / len(changes), 2)


def collect(offline: bool = False) -> dict:
    if offline:
        return _from_sample(None)
    quotes: list[dict] = []
    errors: list[str] = []
    grouped: dict[str, list[dict]] = {name: [] for name in GROUPS}
    for group, symbols in GROUPS.items():
        for symbol, label in symbols.items():
            try:
                parsed = parse_chart(fetch_json(chart_url(symbol), timeout=15), symbol, label)
            except FetchError as exc:
                errors.append(str(exc))
                continue
            if parsed is None:
                errors.append(f"{symbol}: chart had no usable closes")
                continue
            parsed["group"] = group
            quotes.append(parsed)
            grouped[group].append(parsed)
    if not quotes:
        return _from_sample("; ".join(errors) or "no quotes")
    group_changes = {
        name: _group_mean(rows) for name, rows in grouped.items() if rows
    }
    return envelope(
        signal_id="apparel_and_luxury_markets",
        signal_class="markets",
        evidence="plausible",
        predicts="Whether an apparel, luxury, textile, or retail basket is already up or down over roughly six months. Not next season's look.",
        lead_time="Coincident to lagging for aesthetics. Long-cycle only, and weakly, for the level of luxury demand.",
        source_name="Yahoo Finance chart endpoint",
        source_url="https://query1.finance.yahoo.com/v8/finance/chart/NKE?interval=1d&range=6mo",
        mode="live",
        reading={
            "window": "6mo daily closes",
            "quotes": quotes,
            "group_change_pct": group_changes,
        },
        note=NOTE,
        error="; ".join(errors) or None,
    )


def _from_sample(error: str | None) -> dict:
    sample = load_sample("markets")
    return envelope(
        signal_id="apparel_and_luxury_markets",
        signal_class="markets",
        evidence="plausible",
        predicts="Whether an apparel, luxury, textile, or retail basket is already up or down over roughly six months. Not next season's look.",
        lead_time="Coincident to lagging for aesthetics. Long-cycle only, and weakly, for the level of luxury demand.",
        source_name="Checked-in sample, because quotes were unreachable",
        source_url="https://query1.finance.yahoo.com/v8/finance/chart/NKE?interval=1d&range=6mo",
        mode="sample",
        reading=sample,
        note=NOTE + " This row is an illustrative sample, not a live quote.",
        error=error,
    )
