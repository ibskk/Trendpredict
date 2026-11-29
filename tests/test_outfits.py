from trendpredict.analyze import analyze
from trendpredict.lexicon import slot_of
from trendpredict.outfits import build_outfits
from conftest import AS_OF


def test_outfit_uses_co_mentions(seeded):
    trends, corpus = analyze(seeded, AS_OF)
    outfits = build_outfits(trends, corpus, count=3)
    first = outfits[0]
    assert first.hero.item == "barn jacket"
    assert first.palette[0]["name"] == "olive"
    assert first.materials[0] == "canvas"
    assert first.aesthetic == "workwear"
    supporting = {p.slot: p.item for p in first.supporting}
    assert supporting["footwear"] == "loafers"
    assert {"top", "bottom", "footwear"} <= set(supporting)
    assert first.hero.label == "olive canvas barn jacket"
    assert "barn jacket" in first.prompt and "No text" in first.prompt


def test_heroes_are_distinct_and_skip_declining(seeded):
    trends, corpus = analyze(seeded, AS_OF)
    outfits = build_outfits(trends, corpus, count=3)
    heroes = [o.hero.item for o in outfits]
    assert len(set(heroes)) == len(heroes) == 3
    assert "jeans" not in heroes
    assert len({slot_of(h) for h in heroes}) == 3
