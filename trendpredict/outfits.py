"""Outfit concepts built around the strongest trending items.

Supporting pieces, palette and materials come from what the community actually pairs with the
hero piece (co-mentions in the same posts), falling back to overall trend rank, then to staples.
"""

from __future__ import annotations

import re
from collections import Counter
from dataclasses import asdict, dataclass

from .analyze import Corpus, TermTrend
from .lexicon import ACCESSORY, BAG, BOTTOM, FOOTWEAR, ITEMS, ONE_PIECE, OUTERWEAR, TOP, hex_of, slot_of

CORE_SLOTS = (TOP, BOTTOM, FOOTWEAR)
ACCENT_SLOTS = (BAG, ACCESSORY)
STAPLES = {TOP: "t-shirt", BOTTOM: "jeans", FOOTWEAR: "sneakers", OUTERWEAR: "overcoat",
           BAG: "tote bag", ACCESSORY: "belt", ONE_PIECE: "slip dress"}
FALLBACK_PALETTE = ("black", "white", "grey")
HERO_STATUSES = {"emerging", "rising", "core", "stable", "tracking"}


@dataclass
class Piece:
    slot: str
    item: str
    color: str
    material: str | None

    @property
    def label(self) -> str:
        material = self.material if self.material and self.material not in self.item else None
        return " ".join(part for part in (self.color, material, self.item) if part)


@dataclass
class Outfit:
    outfit_id: str
    hero: Piece
    supporting: list[Piece]
    palette: list[dict]
    materials: list[str]
    aesthetic: str | None
    hero_status: str
    hero_mentions: int
    hero_growth: float | None
    rationale: str
    prompt: str
    image: str | None = None

    def to_dict(self) -> dict:
        data = asdict(self)
        data["hero"]["label"] = self.hero.label
        for piece, raw in zip(self.supporting, data["supporting"]):
            raw["label"] = piece.label
        return data


def _slug(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")


def _co_mentions(corpus: Corpus, hero: str) -> Counter[tuple[str, str]]:
    counts: Counter[tuple[str, str]] = Counter()
    for terms in corpus.post_terms.values():
        if ("item", hero) in terms:
            counts.update(t for t in terms if t != ("item", hero))
    return counts


def _rank(category: str, co: Counter, trends: dict[str, list[TermTrend]], allowed=None) -> list[str]:
    """Terms ordered by co-mention with the hero first, then by overall trend score."""
    trend_rank = [t.term for t in trends.get(category, []) if t.status != "declining"]
    paired = [term for (cat, term), _ in co.most_common() if cat == category]
    ordered = list(dict.fromkeys(paired + trend_rank))
    return [term for term in ordered if allowed is None or allowed(term)]


def _pick_heroes(items: list[TermTrend], count: int) -> list[TermTrend]:
    candidates = [t for t in items if t.status in HERO_STATUSES]
    picked, used_slots = [], set()
    for t in candidates:  # first pass: one hero per slot for range across the set
        if slot_of(t.term) not in used_slots:
            picked.append(t)
            used_slots.add(slot_of(t.term))
        if len(picked) == count:
            return picked
    picked += [t for t in candidates if t not in picked][: count - len(picked)]
    return picked


def _rationale(hero: TermTrend, co: Counter, palette: list[str]) -> str:
    parts = [f"{hero.term} appears in {hero.recent} recent posts ({hero.recent_share:.1%} of the window)"]
    if hero.growth is not None:
        parts.append(f"{hero.growth:.1f}x its baseline share")
    paired = co.get(("color", palette[0]), 0)
    if paired:
        parts.append(f"paired with {palette[0]} in {paired} of those posts")
    return "; ".join(parts) + "."


def _prompt(hero: Piece, supporting: list[Piece], palette: list[str], materials: list[str], aesthetic: str | None) -> str:
    lines = [
        "Full-length editorial fashion photograph of a single model.",
        f"Focal piece: {hero.label}.",
        f"Styled with {', '.join(p.label for p in supporting)}." if supporting else "",
        f"Palette: {', '.join(palette)}. Fabrics: {', '.join(materials)}." if materials else f"Palette: {', '.join(palette)}.",
        f"Styling direction: {aesthetic}." if aesthetic else "",
        "Seamless neutral studio backdrop, soft directional key light, 50mm lens, true-to-life fabric texture.",
        "No text, no logos, no watermarks.",
    ]
    return " ".join(line for line in lines if line)


def build_outfits(trends: dict[str, list[TermTrend]], corpus: Corpus, count: int = 3) -> list[Outfit]:
    outfits = []
    for hero_trend in _pick_heroes(trends.get("item", []), count):
        hero_item, hero_slot = hero_trend.term, slot_of(hero_trend.term)
        co = _co_mentions(corpus, hero_item)

        palette = _rank("color", co, trends)[:3]
        palette += [c for c in FALLBACK_PALETTE if c not in palette][: 3 - len(palette)]
        materials = [term for (cat, term), _ in co.most_common() if cat == "material"][:2]
        aesthetics = _rank("aesthetic", co, trends)

        if hero_slot == ONE_PIECE:
            slots = [FOOTWEAR, OUTERWEAR]
        else:
            slots = [s for s in CORE_SLOTS if s != hero_slot]
        if hero_slot not in ACCENT_SLOTS:
            accent_rank = {s: sum(n for (cat, term), n in co.items() if cat == "item" and slot_of(term) == s)
                           for s in ACCENT_SLOTS}
            slots.append(max(ACCENT_SLOTS, key=lambda s: accent_rank[s]))

        hero = Piece(hero_slot, hero_item, palette[0], materials[0] if materials else None)
        supporting = []
        for i, slot in enumerate(slots):
            choices = _rank("item", co, trends, allowed=lambda term, s=slot: term in ITEMS and slot_of(term) == s)
            item = choices[0] if choices else STAPLES[slot]
            color = palette[(i + 1) % len(palette)]
            supporting.append(Piece(slot, item, color, None))

        outfits.append(Outfit(
            outfit_id=f"{corpus.as_of:%Y%m%d}-{_slug(hero_item)}",
            hero=hero,
            supporting=supporting,
            palette=[{"name": c, "hex": hex_of(c)} for c in palette],
            materials=materials,
            aesthetic=aesthetics[0] if aesthetics else None,
            hero_status=hero_trend.status,
            hero_mentions=hero_trend.recent,
            hero_growth=hero_trend.growth,
            rationale=_rationale(hero_trend, co, palette),
            prompt=_prompt(hero, supporting, palette, materials, aesthetics[0] if aesthetics else None),
        ))
    return outfits
