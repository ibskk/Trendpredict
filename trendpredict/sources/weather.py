"""Temperature in one consumer city. Category timing, not a style call."""

from __future__ import annotations

from datetime import date, timedelta
from urllib.parse import urlencode

from trendpredict.http_client import FetchError, fetch_json
from trendpredict.samples import load_sample
from trendpredict.signals import envelope

CITY = "New York"
LATITUDE = 40.7128
LONGITUDE = -74.0060
NOTE = (
    "Proven for seasonal category timing: weather predicts coat and knit search "
    "versus lighter clothes. This row is the temperature in one city. It does "
    "not estimate search volume or sales."
)


def _mean(values: list) -> float | None:
    numbers = [float(value) for value in values if isinstance(value, (int, float))]
    if not numbers:
        return None
    return round(sum(numbers) / len(numbers), 1)


def _archive_url(start: date, end: date) -> str:
    query = urlencode(
        {
            "latitude": LATITUDE,
            "longitude": LONGITUDE,
            "start_date": start.isoformat(),
            "end_date": end.isoformat(),
            "daily": "temperature_2m_max",
            "timezone": "America/New_York",
        }
    )
    return f"https://archive-api.open-meteo.com/v1/archive?{query}"


def _forecast_url() -> str:
    query = urlencode(
        {
            "latitude": LATITUDE,
            "longitude": LONGITUDE,
            "daily": "temperature_2m_max",
            "forecast_days": 7,
            "timezone": "America/New_York",
        }
    )
    return f"https://api.open-meteo.com/v1/forecast?{query}"


def _window_sentence(forecast_mean: float | None) -> str:
    if forecast_mean is None:
        return "No forecast temperature was returned."
    if forecast_mean < 10:
        return (
            "The next week is cold in this city. Published work links that kind of "
            "weather to search for coats and knits, not to a specific style."
        )
    if forecast_mean > 22:
        return (
            "The next week is warm in this city. Published work links that kind of "
            "weather to search for lighter clothes, not to a specific style."
        )
    return (
        "The next week is mild in this city. Seasonal category timing is mixed, "
        "and this is not a style call."
    )


def collect(offline: bool = False) -> dict:
    if offline:
        return _from_sample(None)
    errors: list[str] = []
    yesterday = date.today() - timedelta(days=1)
    start = yesterday - timedelta(days=6)
    recent = None
    forecast = None
    try:
        archive = fetch_json(_archive_url(start, yesterday), timeout=20)
        recent = _mean(((archive.get("daily") or {}).get("temperature_2m_max")) or [])
    except FetchError as exc:
        errors.append(str(exc))
    try:
        ahead = fetch_json(_forecast_url(), timeout=20)
        forecast = _mean(((ahead.get("daily") or {}).get("temperature_2m_max")) or [])
    except FetchError as exc:
        errors.append(str(exc))
    if recent is None and forecast is None:
        return _from_sample("; ".join(errors) or "no temperatures")
    return envelope(
        signal_id="weather_category_timing",
        signal_class="weather",
        evidence="proven",
        predicts="Whether this city is in a cold or warm window associated with outerwear versus lighter clothes.",
        lead_time="Days to about two weeks, which is the weather forecast horizon, plus the seasonal cycle.",
        source_name="Open-Meteo archive and forecast for New York",
        source_url="https://open-meteo.com/",
        mode="live",
        reading={
            "city": CITY,
            "recent_days": 7,
            "recent_mean_max_c": recent,
            "forecast_days": 7,
            "forecast_mean_max_c": forecast,
            "sentence": _window_sentence(forecast),
        },
        note=NOTE,
        error="; ".join(errors) or None,
    )


def _from_sample(error: str | None) -> dict:
    sample = load_sample("weather")
    return envelope(
        signal_id="weather_category_timing",
        signal_class="weather",
        evidence="proven",
        predicts="Whether this city is in a cold or warm window associated with outerwear versus lighter clothes.",
        lead_time="Days to about two weeks, which is the weather forecast horizon, plus the seasonal cycle.",
        source_name="Checked-in sample, because the weather service was unreachable",
        source_url="https://open-meteo.com/",
        mode="sample",
        reading=sample,
        note=NOTE + " This row is an illustrative sample, not a live forecast.",
        error=error,
    )
