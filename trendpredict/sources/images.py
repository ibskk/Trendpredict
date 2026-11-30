"""Image captions from Wikimedia Commons.

This is a caption census of public files. It is not the visual forecasting
model in Fashion Forward or GeoStyle, and it reports no accuracy.
"""

from __future__ import annotations

from urllib.parse import urlencode

from trendpredict.http_client import FetchError, fetch_json
from trendpredict.samples import load_sample
from trendpredict.signals import envelope
from trendpredict.textutil import count_terms, merge_counts

COMMONS = "https://commons.wikimedia.org/w/api.php"
SEARCHES = (
    "runway fashion clothing",
    "street style fashion",
)

NOTE = (
    "Proven in the literature for style popularity when a vision model is trained "
    "on catalog or street photos (Fashion Forward, GeoStyle). This reading only "
    "counts words in public image titles. It does not score future popularity."
)


def _search_url(query: str) -> str:
    params = {
        "action": "query",
        "generator": "search",
        "gsrsearch": query,
        "gsrnamespace": "6",
        "gsrlimit": "12",
        "prop": "imageinfo",
        "iiprop": "url|mime",
        "iiurlwidth": "400",
        "format": "json",
    }
    return f"{COMMONS}?{urlencode(params)}"


def _parse_pages(payload: dict) -> list[dict]:
    pages = (payload.get("query") or {}).get("pages") or {}
    images = []
    if not isinstance(pages, dict):
        return images
    for page in pages.values():
        if not isinstance(page, dict):
            continue
        title = str(page.get("title") or "").removeprefix("File:")
        info = (page.get("imageinfo") or [{}])[0]
        thumb = info.get("thumburl") or ""
        full = info.get("descriptionurl") or info.get("url") or ""
        if not title:
            continue
        images.append(
            {
                "title": title,
                "thumb_url": thumb if str(thumb).startswith("https://") else "",
                "page_url": full if str(full).startswith("https://") else "",
            }
        )
    images.sort(key=lambda item: item["title"])
    return images


def collect(offline: bool = False) -> dict:
    if offline:
        return _from_sample(None)
    images: list[dict] = []
    errors: list[str] = []
    seen: set[str] = set()
    for query in SEARCHES:
        try:
            for item in _parse_pages(fetch_json(_search_url(query), timeout=20)):
                if item["title"] in seen:
                    continue
                seen.add(item["title"])
                images.append(item)
        except FetchError as exc:
            errors.append(str(exc))
    if not images:
        return _from_sample("; ".join(errors) or "Wikimedia returned no files")
    counts = merge_counts([count_terms(item["title"]) for item in images])
    reading = {
        "image_count": len(images),
        "images": images[:18],
        "term_counts": counts,
        "queries": list(SEARCHES),
    }
    if not counts:
        reading["title_note"] = (
            "File titles in this batch did not include the garment word list. "
            "The thumbnails are still public fashion images."
        )
    return envelope(
        signal_id="social_and_runway_images",
        signal_class="images",
        evidence="proven",
        predicts="Which garment words are attached to public fashion images right now. Papers forecast style popularity from pixels. This run does not.",
        lead_time="About six months in GeoStyle's weekly model, and about a year in Fashion Forward. A caption count has no lead by itself.",
        source_name="Wikimedia Commons file search",
        source_url=COMMONS,
        mode="live",
        reading=reading,
        note=NOTE,
        error="; ".join(errors) or None,
    )


def _from_sample(error: str | None) -> dict:
    sample = load_sample("images")
    return envelope(
        signal_id="social_and_runway_images",
        signal_class="images",
        evidence="proven",
        predicts="Which garment words are attached to public fashion images right now. Papers forecast style popularity from pixels. This run does not.",
        lead_time="About six months in GeoStyle's weekly model, and about a year in Fashion Forward. A caption count has no lead by itself.",
        source_name="Checked-in sample, because Wikimedia was unreachable",
        source_url=COMMONS,
        mode="sample",
        reading=sample,
        note=NOTE + " This row is an illustrative sample, not a live census.",
        error=error,
    )
