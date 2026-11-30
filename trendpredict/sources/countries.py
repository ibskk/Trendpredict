"""Water stress and manufacturing context, plus policy language in fashion RSS.

The freshwater number is a country context. A keyword hit in a headline is not
a detention statistic and is not a wage series.
"""

from __future__ import annotations

from trendpredict.http_client import FetchError, fetch_json, fetch_text
from trendpredict.samples import load_sample
from trendpredict.signals import envelope
from trendpredict.sources.websites import FEEDS, parse_rss
from trendpredict.textutil import count_terms, merge_counts

WATER = "ER.H2O.INTR.PC"
MANUFACTURING = "NV.IND.MANF.ZS"
WATER_COUNTRIES = ("BGD", "IND", "PAK", "CHN", "VNM", "KHM")
MFG_COUNTRIES = ("BGD", "VNM", "CHN", "KHM")
NOTE = (
    "Trade bans and factory disasters have been shown to move sourcing country, "
    "compliance cost, and lead time (UFLPA surveys, Rana Plaza studies). They "
    "have not been shown to move silhouette. This reading is the public context "
    "those papers use: freshwater per person, manufacturing share, and policy "
    "words in fashion headlines. It is not a risk score."
)


def _indicator_url(countries: tuple[str, ...], indicator: str) -> str:
    joined = ";".join(countries)
    return (
        "https://api.worldbank.org/v2/country/"
        f"{joined}/indicator/{indicator}?format=json&mrnev=1&per_page=50"
    )


def parse_world_bank(payload) -> list[dict]:
    if not isinstance(payload, list) or len(payload) < 2 or not isinstance(payload[1], list):
        return []
    rows = []
    for row in payload[1]:
        if not isinstance(row, dict) or row.get("value") is None:
            continue
        try:
            value = float(row["value"])
        except (TypeError, ValueError):
            continue
        country = row.get("country") or {}
        rows.append(
            {
                "iso3": row.get("countryiso3code") or "",
                "country": country.get("value") or "",
                "year": row.get("date"),
                "value": round(value, 2),
            }
        )
    rows.sort(key=lambda item: item["iso3"])
    return rows


def collect(offline: bool = False) -> dict:
    if offline:
        return _from_sample(None)
    errors: list[str] = []
    water: list[dict] = []
    manufacturing: list[dict] = []
    # One country per call. The multi-country form timed out from this host.
    for iso in WATER_COUNTRIES:
        try:
            water.extend(parse_world_bank(fetch_json(_indicator_url((iso,), WATER), timeout=20)))
        except FetchError as exc:
            errors.append(str(exc))
    for iso in MFG_COUNTRIES:
        try:
            manufacturing.extend(
                parse_world_bank(fetch_json(_indicator_url((iso,), MANUFACTURING), timeout=20))
            )
        except FetchError as exc:
            errors.append(str(exc))

    stories = []
    for name, url in FEEDS:
        try:
            stories.extend(parse_rss(fetch_text(url, timeout=20), name, limit=20))
        except FetchError as exc:
            errors.append(str(exc))
    policy_counts = merge_counts(
        [count_terms(f"{item['title']} {item['summary']}") for item in stories]
    ).get("policy", {})

    if not water and not manufacturing and not policy_counts:
        return _from_sample("; ".join(errors) or "no country data")

    return envelope(
        signal_id="labor_and_country",
        signal_class="countries",
        evidence="plausible",
        predicts="Sourcing and fiber-stress context: dry growing countries, manufacturing share, and policy words in current fashion coverage. Not a look.",
        lead_time="Shipment risk can be immediate after a ban. Order-book shifts take one to several seasons. Wage and audit effects take months to years.",
        source_name="World Bank indicators and fashion RSS policy words",
        source_url="https://api.worldbank.org/v2/country/BGD/indicator/ER.H2O.INTR.PC?format=json&mrnev=1",
        mode="live",
        reading={
            "water_m3_per_person": water,
            "water_indicator": WATER,
            "manufacturing_value_added_pct_gdp": manufacturing,
            "manufacturing_indicator": MANUFACTURING,
            "policy_term_counts": policy_counts,
        },
        note=NOTE,
        error="; ".join(errors) or None,
    )


def _from_sample(error: str | None) -> dict:
    sample = load_sample("countries")
    return envelope(
        signal_id="labor_and_country",
        signal_class="countries",
        evidence="plausible",
        predicts="Sourcing and fiber-stress context: dry growing countries, manufacturing share, and policy words in current fashion coverage. Not a look.",
        lead_time="Shipment risk can be immediate after a ban. Order-book shifts take one to several seasons. Wage and audit effects take months to years.",
        source_name="Checked-in sample, because World Bank or the feeds were unreachable",
        source_url="https://api.worldbank.org/v2/country/BGD/indicator/ER.H2O.INTR.PC?format=json&mrnev=1",
        mode="sample",
        reading=sample,
        note=NOTE + " This row is an illustrative sample, not a live indicator.",
        error=error,
    )
