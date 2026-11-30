"""Editorial fashion RSS. Coincident industry language, not item-level sales."""

from __future__ import annotations

import xml.etree.ElementTree as ET

from trendpredict.http_client import FetchError, fetch_text
from trendpredict.samples import load_sample
from trendpredict.signals import envelope
from trendpredict.textutil import count_terms, merge_counts, strip_html

FEEDS = (
    ("The Guardian fashion", "https://www.theguardian.com/fashion/rss"),
    ("Vogue", "https://www.vogue.com/feed/rss"),
    ("WWD", "https://wwd.com/feed/"),
    ("Hypebeast", "https://hypebeast.com/feed"),
)
NOTE = (
    "Product photos plus search interest have been shown to improve new-item "
    "sales forecasts (VISUELLE). These feeds are editorial. They describe the "
    "season the industry is already publishing, so treat them as a vocabulary "
    "census, not as that sales model."
)


def _local(tag: str) -> str:
    return tag.rsplit("}", 1)[-1]


def parse_rss(xml_text: str, source_name: str, limit: int = 15) -> list[dict]:
    try:
        root = ET.fromstring(xml_text)
    except ET.ParseError as exc:
        raise FetchError(source_name, "RSS was not valid XML") from exc
    items = []
    for node in root.iter():
        if _local(node.tag) != "item":
            continue
        title = ""
        link = ""
        summary = ""
        for child in list(node):
            name = _local(child.tag)
            text = "".join(child.itertext()).strip()
            if name == "title" and not title:
                title = strip_html(text)
            elif name == "link" and not link:
                link = text.strip()
            elif name in {"description", "encoded"} and len(text) > len(summary):
                summary = strip_html(text)
        if title:
            items.append(
                {
                    "source": source_name,
                    "title": title,
                    "link": link if link.startswith("https://") else "",
                    "summary": summary[:280],
                }
            )
        if len(items) >= limit:
            break
    return items


def collect(offline: bool = False) -> dict:
    if offline:
        return _from_sample(None)
    stories: list[dict] = []
    errors: list[str] = []
    for name, url in FEEDS:
        try:
            stories.extend(parse_rss(fetch_text(url, timeout=20), name))
        except FetchError as exc:
            errors.append(str(exc))
    if not stories:
        return _from_sample("; ".join(errors) or "no RSS items")
    counts = merge_counts(
        [count_terms(f"{item['title']} {item['summary']}") for item in stories]
    )
    return envelope(
        signal_id="fashion_websites",
        signal_class="websites",
        evidence="plausible",
        predicts="The vocabulary of the current published season. Item-level sales need the product page itself, which these feeds are not.",
        lead_time="Near zero for a headline about a show that already happened. Weeks to a season for true product-level models.",
        source_name="Guardian, Vogue, WWD, and Hypebeast RSS",
        source_url=FEEDS[0][1],
        mode="live",
        reading={
            "story_count": len(stories),
            "stories": stories[:24],
            "term_counts": counts,
        },
        note=NOTE,
        error="; ".join(errors) or None,
    )


def _from_sample(error: str | None) -> dict:
    sample = load_sample("websites")
    return envelope(
        signal_id="fashion_websites",
        signal_class="websites",
        evidence="plausible",
        predicts="The vocabulary of the current published season. Item-level sales need the product page itself, which these feeds are not.",
        lead_time="Near zero for a headline about a show that already happened. Weeks to a season for true product-level models.",
        source_name="Checked-in sample, because the RSS feeds were unreachable",
        source_url=FEEDS[0][1],
        mode="sample",
        reading=sample,
        note=NOTE + " This row is an illustrative sample, not a live crawl.",
        error=error,
    )
