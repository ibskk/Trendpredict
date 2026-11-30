"""Cotton price, optional USDA production, and specialty-fiber gaps.

Cotton futures and the IMF cotton price are cost signals. They are not a
claim about silhouette. Wool, silk, linen, and hemp have no equivalent free
daily series here. Missing keys stay missing.
"""

from __future__ import annotations

from urllib.parse import urlencode, quote

from trendpredict.http_client import FetchError, env_key, fetch_json
from trendpredict.samples import load_sample
from trendpredict.signals import envelope
from trendpredict.sources.markets import parse_chart

COTTON_SYMBOL = "CT=F"
FRED_SERIES = "PCOTTINDUSDM"
NASS_URL = "https://quickstats.nass.usda.gov/api/api_GET/"
NOTE = (
    "Proven for cotton cost and mill substitution toward polyester or rayon "
    "when cotton is expensive or slow (USDA FAS). Not a forecast of cut or color. "
    "Flax shocks hit price before they hit clothes, because yarn pipelines hold "
    "older fiber. Silk is about 0.1 percent of world fiber and cannot move mass apparel."
)


def _cotton_url() -> str:
    encoded = quote(COTTON_SYMBOL, safe="")
    return (
        "https://query1.finance.yahoo.com/v8/finance/chart/"
        f"{encoded}?interval=1d&range=6mo"
    )


def _fred_url(api_key: str) -> str:
    query = urlencode(
        {
            "series_id": FRED_SERIES,
            "api_key": api_key,
            "file_type": "json",
            "sort_order": "desc",
            "limit": "6",
        }
    )
    return f"https://api.stlouisfed.org/fred/series/observations?{query}"


def parse_fred(payload: dict) -> dict | None:
    rows = (payload or {}).get("observations") or []
    usable = []
    for row in rows:
        raw = str(row.get("value") or "")
        if raw in {"", "."}:
            continue
        try:
            usable.append({"date": row.get("date"), "cents_per_pound": float(raw)})
        except (TypeError, ValueError):
            continue
    if not usable:
        return None
    latest = usable[0]
    previous = usable[-1] if len(usable) > 1 else None
    change = None
    if previous and previous["cents_per_pound"]:
        change = round(
            (latest["cents_per_pound"] - previous["cents_per_pound"])
            / previous["cents_per_pound"]
            * 100,
            2,
        )
    return {
        "series": FRED_SERIES,
        "unit": "U.S. cents per pound",
        "latest": latest,
        "comparison": previous,
        "change_pct": change,
        "points": len(usable),
    }


def _nass_url(api_key: str, commodity: str) -> str:
    query = urlencode(
        {
            "key": api_key,
            "commodity_desc": commodity,
            "statisticcat_desc": "PRODUCTION",
            "agg_level_desc": "NATIONAL",
            "freq_desc": "ANNUAL",
            "year__GE": "2019",
            "format": "JSON",
        }
    )
    return f"{NASS_URL}?{query}"


def parse_nass(payload: dict, commodity: str) -> list[dict]:
    rows = (payload or {}).get("data") or []
    parsed = []
    for row in rows:
        if not isinstance(row, dict):
            continue
        parsed.append(
            {
                "commodity": commodity,
                "year": row.get("year"),
                "value": row.get("Value"),
                "unit": row.get("unit_desc"),
                "short_desc": row.get("short_desc"),
            }
        )
    parsed.sort(key=lambda item: str(item.get("year") or ""))
    return parsed[-6:]


def collect(offline: bool = False) -> dict:
    if offline:
        return _from_sample(None)
    errors: list[str] = []
    reading: dict = {
        "illustrative": False,
        "cotton_futures": None,
        "fred_cotton": None,
        "nass_production": [],
        "specialty_fibers": _specialty_notes(live_gap=True),
    }
    try:
        chart = fetch_json(_cotton_url(), timeout=15)
        reading["cotton_futures"] = parse_chart(chart, COTTON_SYMBOL, "ICE cotton futures")
        if reading["cotton_futures"] is None:
            errors.append("CT=F: chart had no usable closes")
    except FetchError as exc:
        errors.append(str(exc))

    fred_key = env_key("FRED_API_KEY")
    if fred_key:
        try:
            reading["fred_cotton"] = parse_fred(fetch_json(_fred_url(fred_key), timeout=20))
        except FetchError as exc:
            errors.append(str(exc))
    else:
        reading["fred_cotton_status"] = "FRED_API_KEY is not set. Monthly IMF cotton price was skipped."

    nass_key = env_key("NASS_API_KEY")
    if nass_key:
        for commodity in ("COTTON", "WOOL", "HEMP"):
            try:
                payload = fetch_json(_nass_url(nass_key, commodity), timeout=25)
                reading["nass_production"].extend(parse_nass(payload, commodity))
            except FetchError as exc:
                errors.append(f"{commodity}: {exc}")
    else:
        reading["nass_status"] = (
            "NASS_API_KEY is not set. U.S. cotton, wool, and hemp production was skipped."
        )

    if reading["cotton_futures"] is None and reading["fred_cotton"] is None and not reading["nass_production"]:
        return _from_sample("; ".join(errors) or "no fiber series")

    return envelope(
        signal_id="fiber_and_farmer",
        signal_class="fibers",
        evidence="proven",
        predicts="Cost and substitution pressure on cotton, plus whether a U.S. production series is available. Not which garment shape wins.",
        lead_time="A buying season to a crop year for cotton. Flax volume is buffered about one season by existing yarn.",
        source_name="ICE cotton futures, with optional FRED PCOTTINDUSDM and USDA NASS",
        source_url="https://fred.stlouisfed.org/series/PCOTTINDUSDM",
        mode="live",
        reading=reading,
        note=NOTE,
        error="; ".join(errors) or None,
    )


def _specialty_notes(live_gap: bool) -> list[dict]:
    gap = (
        "No free daily price was queried for this fiber."
        if live_gap
        else "Illustrative sample. Not a price."
    )
    return [
        {
            "fiber": "wool",
            "grade": "plausible",
            "detail": gap + " Apparel wool is about 1 percent of world fiber and has been losing suiting demand for years.",
        },
        {
            "fiber": "silk",
            "grade": "plausible",
            "detail": gap + " Silk is about 0.1 percent of world fiber. A price move stays inside luxury and specialist cloth.",
        },
        {
            "fiber": "linen",
            "grade": "plausible",
            "detail": gap
            + " European flax shocks show up in price before the clothes, because the next season is often already spun.",
        },
        {
            "fiber": "hemp",
            "grade": "plausible",
            "detail": gap + " Hemp uses less water than cotton. Acreage has not been shown to forecast which garments sell.",
        },
    ]


def _from_sample(error: str | None) -> dict:
    sample = load_sample("fibers")
    return envelope(
        signal_id="fiber_and_farmer",
        signal_class="fibers",
        evidence="proven",
        predicts="Cost and substitution pressure on cotton, plus whether a U.S. production series is available. Not which garment shape wins.",
        lead_time="A buying season to a crop year for cotton. Flax volume is buffered about one season by existing yarn.",
        source_name="Checked-in sample, because cotton quotes and keyed farm series were unavailable",
        source_url="https://fred.stlouisfed.org/series/PCOTTINDUSDM",
        mode="sample",
        reading=sample,
        note=NOTE + " This row is an illustrative sample, not a live price.",
        error=error,
    )
