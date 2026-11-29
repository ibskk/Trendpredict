from __future__ import annotations

import re
from functools import lru_cache

from .lexicon import vocab

# Plural forms whose singular is an unrelated everyday word.
KEEP_PLURAL = {"shorts", "kicks", "slides", "shades", "jorts", "khakis", "2000s"}


def _surface_pattern(form: str) -> str:
    if form.endswith("s") and not form.endswith("ss") and form not in KEEP_PLURAL:
        form = form[:-1]  # "loafers" also matches "loafer"; the suffix below restores the plural
    # Hyphens and spaces are interchangeable in posts ("t-shirt" / "t shirt").
    escaped = re.escape(form).replace(r"\-", "[- ]?").replace(r"\ ", "[- ]?")
    return escaped + "(?:s|es)?"


@lru_cache(maxsize=1)
def _matchers() -> dict[str, tuple[re.Pattern[str], dict[str, str]]]:
    matchers = {}
    for category, terms in vocab().items():
        surface_to_term = {form.lower(): term for term, forms in terms.items() for form in forms}
        ordered = sorted(surface_to_term, key=len, reverse=True)
        alternation = "|".join(f"(?P<g{i}>{_surface_pattern(form)})" for i, form in enumerate(ordered))
        pattern = re.compile(rf"(?<![a-z0-9])(?:{alternation})(?![a-z0-9])")
        group_to_term = {f"g{i}": surface_to_term[form] for i, form in enumerate(ordered)}
        matchers[category] = (pattern, group_to_term)
    return matchers


def extract(text: str) -> set[tuple[str, str]]:
    """Return the distinct (category, canonical term) pairs mentioned in text."""
    lowered = text.lower()
    found: set[tuple[str, str]] = set()
    for category, (pattern, group_to_term) in _matchers().items():
        for match in pattern.finditer(lowered):
            found.add((category, group_to_term[match.lastgroup]))
    return found
