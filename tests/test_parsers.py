from trendpredict.sources.comments import _mastodon_lines, _reddit_lines, dedupe_posts
from trendpredict.sources.countries import parse_world_bank
from trendpredict.sources.fibers import parse_fred, parse_nass
from trendpredict.sources.markets import parse_chart
from trendpredict.sources.websites import parse_rss
from trendpredict.sources.weather import _window_sentence


def test_parse_chart_uses_closes_not_a_label():
    payload = {
        "chart": {
            "result": [
                {
                    "meta": {"currency": "USD", "regularMarketPrice": 80},
                    "indicators": {"quote": [{"close": [100, None, 110]}]},
                }
            ]
        }
    }
    parsed = parse_chart(payload, "NKE", "Nike")
    assert parsed["change_pct"] == 10.0
    assert parsed["sessions"] == 2
    assert parsed["price"] == 80
    assert parse_chart({"chart": {"result": None}}, "NKE", "Nike") is None


def test_parse_rss_strips_html_and_ignores_bad_links():
    xml = """<?xml version="1.0"?>
    <rss><channel>
      <item>
        <title>Linen &amp; trench</title>
        <link>http://insecure.example/nope</link>
        <description><![CDATA[<p>Wool coat</p>]]></description>
      </item>
    </channel></rss>
    """
    items = parse_rss(xml, "Example")
    assert items[0]["title"] == "Linen & trench"
    assert items[0]["link"] == ""
    assert "Wool coat" in items[0]["summary"]
    assert "<p>" not in items[0]["summary"]


def test_world_bank_and_farm_parsers():
    water = parse_world_bank(
        [
            {"page": 1},
            [
                {
                    "countryiso3code": "BGD",
                    "country": {"value": "Bangladesh"},
                    "date": "2021",
                    "value": 100.5,
                },
                {"countryiso3code": "IND", "country": {"value": "India"}, "date": "2021", "value": None},
            ],
        ]
    )
    assert water == [{"iso3": "BGD", "country": "Bangladesh", "year": "2021", "value": 100.5}]
    fred = parse_fred(
        {
            "observations": [
                {"date": "2026-09-01", "value": "110"},
                {"date": "2026-08-01", "value": "."},
                {"date": "2026-07-01", "value": "100"},
            ]
        }
    )
    assert fred["latest"]["cents_per_pound"] == 110
    assert fred["change_pct"] == 10.0
    nass = parse_nass(
        {"data": [{"year": "2020", "Value": "1", "unit_desc": "LB", "short_desc": "COTTON, PRODUCTION"}]},
        "COTTON",
    )
    assert nass[0]["commodity"] == "COTTON"
    assert nass[0]["year"] == "2020"


def test_comment_parsers_skip_sensitive_and_removed():
    lines = _mastodon_lines(
        [
            {"sensitive": True, "content": "<p>hidden jacket</p>"},
            {"sensitive": False, "content": "<p>A wool coat</p>"},
        ]
    )
    assert lines == ["A wool coat"]
    unique = dedupe_posts(
        [
            [("1", "wool coat"), ("2", "linen dress")],
            [("1", "wool coat"), ("3", "silk skirt")],
        ]
    )
    assert unique == ["wool coat", "linen dress", "silk skirt"]
    reddit = _reddit_lines(
        {
            "data": {
                "children": [
                    {"data": {"title": "silk skirt", "selftext": "[removed]"}},
                    {"data": {"title": "linen dress", "selftext": "kept"}},
                ]
            }
        }
    )
    assert reddit == ["silk skirt", "linen dress kept"]


def test_weather_sentence_does_not_invent_a_rate():
    cold = _window_sentence(4)
    warm = _window_sentence(26)
    assert "coat" in cold.lower()
    assert "%" not in cold
    assert "lighter" in warm.lower()
    assert "%" not in warm
