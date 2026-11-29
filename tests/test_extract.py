from trendpredict.extract import extract


def test_longest_match_and_aliases():
    found = extract("Fit check: Black moto jacket, baggy jeans, dad shoes. Quiet luxury in camel wool.")
    assert ("item", "leather jacket") in found
    assert ("item", "baggy jeans") in found
    assert ("item", "jeans") not in found
    assert ("item", "chunky sneakers") in found
    assert {("color", "black"), ("color", "tan"), ("material", "wool"), ("aesthetic", "quiet luxury")} <= found


def test_plurals_hyphens_and_word_boundaries():
    assert ("item", "t-shirt") in extract("three t shirts")
    assert ("item", "loafers") in extract("penny loafer")
    assert ("color", "tan") not in extract("tangent")
    assert extract("") == set()
