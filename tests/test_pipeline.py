import json
from pathlib import Path

from trendpredict.analyze import assert_no_accuracy
from trendpredict.http_client import FetchError, redact_url
from trendpredict.pipeline import run
from trendpredict.textutil import count_terms

ROOT = Path(__file__).resolve().parents[1]


def test_term_counts_use_word_boundaries_and_phrases():
    counts = count_terms(
        "<p>A suitable quiet luxury leather jacket. Grey and gray coats.</p>"
    )
    assert "suit" not in counts.get("garment", {})
    assert counts["garment"]["jacket"] == 1
    assert counts["garment"]["coat"] == 1
    assert counts["aesthetic"]["quiet luxury"] == 1
    assert counts["fiber"]["leather"] == 1
    assert counts["color"]["grey"] == 2
    assert count_terms("see https://example.com/leather-jacket-photo") == {}


def test_phrases_require_word_boundaries():
    assert "wide leg" not in count_terms("worldwide leg injury").get("garment", {})
    assert "old money" not in count_terms("gold money").get("aesthetic", {})
    counted = count_terms("wide leg trousers and quiet luxury, not gold money")
    assert counted["garment"]["wide leg"] == 1
    assert counted["aesthetic"]["quiet luxury"] == 1
    assert "old money" not in counted.get("aesthetic", {})


def test_redact_strips_keys_from_errors():
    secret = "super-secret-value"
    url = f"https://api.example.test/series?api_key={secret}&file_type=json"
    assert secret not in redact_url(url)
    assert secret not in str(FetchError(url, "HTTP 400"))


def test_offline_report_has_every_class_and_no_accuracy():
    report = run(offline=True)
    assert_no_accuracy(report)
    classes = {signal["signal_class"] for signal in report["signals"]}
    assert classes == {
        "images",
        "comments",
        "websites",
        "markets",
        "fibers",
        "countries",
        "weather",
    }
    assert all(signal["mode"] == "sample" for signal in report["signals"])
    assert all(signal["evidence"] in {"proven", "plausible"} for signal in report["signals"])
    heroes = [item["hero_piece"] for item in report["hypotheses"]]
    assert heroes[0] == "jacket"
    assert "article summaries" in report["hypotheses"][0]["basis"]
    assert "illustrative" in json.dumps(report).lower()


def test_committed_report_has_live_signals_and_no_accuracy_field():
    report = json.loads((ROOT / "data" / "latest_signals.json").read_text(encoding="utf-8"))
    assert_no_accuracy(report)
    assert len(report["signals"]) == 7
    assert any(signal["mode"] == "live" for signal in report["signals"])
    assert report["hypotheses"]
    assert report["not_used"]


def test_page_drops_expired_image_links_and_false_volume_claim():
    html = (ROOT / "index.html").read_text(encoding="utf-8")
    app = (ROOT / "app.js").read_text(encoding="utf-8")
    rail = (ROOT / "rail.js").read_text(encoding="utf-8")
    assert "oaidalleapiprodscus" not in html
    assert "1,500" not in html
    assert "latest_signals.json" in app
    order = ["Men", "Women", "Unisex", "Sports", "High fashion", "Work"]
    positions = [rail.index(f'"{name}"') for name in order]
    assert positions == sorted(positions)
    assert 'id="search"' in html
    archive = json.loads((ROOT / "trend_collection_20260106_131326.json").read_text())
    assert all(outfit["image_url"] is None for outfit in archive["outfits"])
    assert "oaidalleapiprodscus" not in json.dumps(archive)


def test_sources_do_not_embed_secrets():
    text = "\n".join(
        path.read_text(encoding="utf-8")
        for path in (ROOT / "trendpredict").rglob("*.py")
    )
    assert "api_key=\"" not in text
    assert "NASS_API_KEY=" not in text
    assert "FRED_API_KEY=" not in text
