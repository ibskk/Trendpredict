"""Lexicon counts over public captions and posts.

Counts are occurrences of a fixed word list. They are not a sentiment model
and they are not a forecast score.
"""

from __future__ import annotations

import re
from html.parser import HTMLParser

# Longer phrases first so "quiet luxury" is not lost inside other tokens.
_PHRASES: tuple[tuple[str, str], ...] = (
    ("quiet luxury", "aesthetic"),
    ("old money", "aesthetic"),
    ("mob wife", "aesthetic"),
    ("wide leg", "garment"),
    ("ballet flat", "garment"),
    ("forced labor", "policy"),
)

_TOKENS: tuple[tuple[str, str, str], ...] = (
    ("jacket", "garment", r"jackets?"),
    ("coat", "garment", r"coats?"),
    ("dress", "garment", r"dresses?"),
    ("skirt", "garment", r"skirts?"),
    ("jeans", "garment", r"jeans"),
    ("denim", "garment", r"denim"),
    ("trouser", "garment", r"trousers?"),
    ("pant", "garment", r"pants?"),
    ("sneaker", "garment", r"sneakers?"),
    ("boot", "garment", r"boots?"),
    ("loafer", "garment", r"loafers?"),
    ("bag", "garment", r"bags?"),
    ("heel", "garment", r"heels?"),
    ("knit", "garment", r"knits?|knitwear"),
    ("sweater", "garment", r"sweaters?"),
    ("cardigan", "garment", r"cardigans?"),
    ("blazer", "garment", r"blazers?"),
    ("suit", "garment", r"suits?"),
    ("hoodie", "garment", r"hoodies?"),
    ("shirt", "garment", r"shirts?"),
    ("trench", "garment", r"trench(?:es|coat)?"),
    ("cargo", "garment", r"cargos?"),
    ("cotton", "fiber", r"cotton"),
    ("wool", "fiber", r"wool"),
    ("silk", "fiber", r"silk"),
    ("linen", "fiber", r"linen"),
    ("hemp", "fiber", r"hemp"),
    ("leather", "fiber", r"leather"),
    ("polyester", "fiber", r"polyester"),
    ("cashmere", "fiber", r"cashmere"),
    ("black", "color", r"black"),
    ("white", "color", r"white"),
    ("red", "color", r"red"),
    ("blue", "color", r"blue"),
    ("green", "color", r"green"),
    ("brown", "color", r"brown"),
    ("beige", "color", r"beige"),
    ("grey", "color", r"gr[ae]y"),
    ("pink", "color", r"pink"),
    ("yellow", "color", r"yellow"),
    ("navy", "color", r"navy"),
    ("cream", "color", r"cream"),
    ("olive", "color", r"olive"),
    ("burgundy", "color", r"burgundy"),
    ("cottagecore", "aesthetic", r"cottagecore"),
    ("gorpcore", "aesthetic", r"gorpcore"),
    ("balletcore", "aesthetic", r"balletcore"),
    ("workwear", "aesthetic", r"workwear"),
    ("y2k", "aesthetic", r"y2k"),
    ("boho", "aesthetic", r"boho"),
    ("minimal", "aesthetic", r"minimal(?:ist)?"),
    ("prep", "aesthetic", r"preppy|prep"),
    ("tariff", "policy", r"tariffs?"),
    ("ban", "policy", r"bans?|banned"),
    ("uflpa", "policy", r"uflpa"),
    ("xinjiang", "policy", r"xinjiang"),
    ("strike", "policy", r"strikes?"),
    ("wage", "policy", r"wages?"),
    ("drought", "policy", r"droughts?"),
    ("flood", "policy", r"floods?|flooding"),
)


class _TextExtractor(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.parts: list[str] = []

    def handle_data(self, data: str) -> None:
        self.parts.append(data)


def strip_html(value: str) -> str:
    parser = _TextExtractor()
    parser.feed(value or "")
    parser.close()
    text = " ".join(parser.parts)
    return re.sub(r"\s+", " ", text).strip()


def count_terms(text: str) -> dict[str, dict[str, int]]:
    """Return {group: {term: count}} for terms that appear at least once."""
    haystack = strip_html(text)
    haystack = re.sub(r"https?://\S+", " ", haystack).lower()
    grouped: dict[str, dict[str, int]] = {}
    consumed = [False] * len(haystack)

    def _add(term: str, group: str, start: int, end: int) -> None:
        if any(consumed[start:end]):
            return
        for index in range(start, end):
            consumed[index] = True
        grouped.setdefault(group, {})
        grouped[group][term] = grouped[group].get(term, 0) + 1

    for phrase, group in _PHRASES:
        start = 0
        while True:
            found = haystack.find(phrase, start)
            if found < 0:
                break
            _add(phrase, group, found, found + len(phrase))
            start = found + len(phrase)

    for term, group, pattern in _TOKENS:
        for match in re.finditer(rf"\b(?:{pattern})\b", haystack):
            _add(term, group, match.start(), match.end())
    return grouped


def merge_counts(parts: list[dict[str, dict[str, int]]]) -> dict[str, dict[str, int]]:
    merged: dict[str, dict[str, int]] = {}
    for part in parts:
        for group, terms in part.items():
            bucket = merged.setdefault(group, {})
            for term, count in terms.items():
                bucket[term] = bucket.get(term, 0) + count
    return merged
