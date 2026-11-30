"""Community language from Mastodon tag timelines and, when reachable, Reddit.

Reddit blocks many hosts. A failure there is recorded and does not invent posts.
"""

from __future__ import annotations

from urllib.parse import quote

from trendpredict.http_client import FetchError, fetch_json
from trendpredict.samples import load_sample
from trendpredict.signals import envelope
from trendpredict.textutil import count_terms, merge_counts, strip_html

MASTODON_TAGS = ("fashion", "streetwear", "sustainablefashion")
REDDIT_SUBS = ("femalefashionadvice", "malefashionadvice", "streetwear")
NOTE = (
    "Plausible, and the published sign is mixed. One retailer study found a "
    "15-day gap between Facebook posts and clothing sales, with social posts "
    "associated with lower sales in that sample. Image models beat text when "
    "both exist. A term count is not a unit forecast."
)


def _mastodon_url(tag: str) -> str:
    return f"https://mastodon.social/api/v1/timelines/tag/{quote(tag)}?limit=20"


def _reddit_url(sub: str) -> str:
    return f"https://www.reddit.com/r/{sub}/new.json?limit=25&raw_json=1"


def _mastodon_posts(payload) -> list[tuple[str, str]]:
    posts = []
    if not isinstance(payload, list):
        return posts
    for status in payload:
        if not isinstance(status, dict) or status.get("sensitive"):
            continue
        text = strip_html(str(status.get("content") or ""))
        if text:
            posts.append((str(status.get("id") or ""), text))
    return posts


def dedupe_posts(batches: list[list[tuple[str, str]]]) -> list[str]:
    """Drop a post that appears in more than one tag timeline."""
    seen: set[str] = set()
    lines: list[str] = []
    for batch in batches:
        for post_id, text in batch:
            key = f"id:{post_id}" if post_id else f"text:{text}"
            if key in seen:
                continue
            seen.add(key)
            lines.append(text)
    return lines


def _mastodon_lines(payload) -> list[str]:
    return [text for _post_id, text in _mastodon_posts(payload)]


def _term_hits(line: str) -> int:
    counts = count_terms(line)
    return sum(sum(terms.values()) for terms in counts.values())


def _reddit_lines(payload) -> list[str]:
    lines = []
    children = ((payload or {}).get("data") or {}).get("children") or []
    for child in children:
        data = (child or {}).get("data") or {}
        title = str(data.get("title") or "").strip()
        body = str(data.get("selftext") or "").strip()
        if body in {"[removed]", "[deleted]"}:
            body = ""
        text = " ".join(part for part in (title, body) if part)
        if text:
            lines.append(text)
    return lines


def collect(offline: bool = False) -> dict:
    if offline:
        return _from_sample(None)
    lines: list[str] = []
    errors: list[str] = []
    reddit_posts = 0
    mastodon_batches: list[list[tuple[str, str]]] = []
    for tag in MASTODON_TAGS:
        try:
            mastodon_batches.append(_mastodon_posts(fetch_json(_mastodon_url(tag), timeout=20)))
        except FetchError as exc:
            errors.append(str(exc))
    lines.extend(dedupe_posts(mastodon_batches))
    mastodon_posts = len(lines)
    for sub in REDDIT_SUBS:
        try:
            batch = _reddit_lines(fetch_json(_reddit_url(sub), timeout=15))
            reddit_posts += len(batch)
            lines.extend(batch)
        except FetchError as exc:
            errors.append(str(exc))
    if not lines:
        return _from_sample("; ".join(errors) or "no public posts returned")
    counts = merge_counts([count_terms(line) for line in lines])
    ranked = sorted(lines, key=_term_hits, reverse=True)
    excerpts = [line[:180] for line in ranked if _term_hits(line) > 0][:6]
    if not excerpts:
        excerpts = [line[:180] for line in lines[:6]]
    return envelope(
        signal_id="community_language",
        signal_class="comments",
        evidence="plausible",
        predicts="Names people are using for clothes and aesthetics. Not units sold.",
        lead_time="About 15 days in one retailer study. Longer lags for named aesthetics are anecdotal.",
        source_name="Mastodon public tag timelines and Reddit public JSON",
        source_url="https://mastodon.social/api/v1/timelines/tag/fashion",
        mode="live",
        reading={
            "post_count": len(lines),
            "mastodon_posts": mastodon_posts,
            "reddit_posts": reddit_posts,
            "term_counts": counts,
            "excerpts": excerpts,
        },
        note=NOTE,
        error="; ".join(errors) or None,
    )


def _from_sample(error: str | None) -> dict:
    sample = load_sample("comments")
    return envelope(
        signal_id="community_language",
        signal_class="comments",
        evidence="plausible",
        predicts="Names people are using for clothes and aesthetics. Not units sold.",
        lead_time="About 15 days in one retailer study. Longer lags for named aesthetics are anecdotal.",
        source_name="Checked-in sample, because community feeds were unreachable",
        source_url="https://mastodon.social/api/v1/timelines/tag/fashion",
        mode="sample",
        reading=sample,
        note=NOTE + " This row is an illustrative sample, not live community text.",
        error=error,
    )
