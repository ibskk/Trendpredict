import json
from datetime import timedelta

from trendpredict.cli import main
from conftest import AS_OF


def test_import_analyze_build(tmp_path, monkeypatch):
    monkeypatch.delenv("TRENDPREDICT_DB_URL", raising=False)
    rows = [{"id": str(i), "source": "r/test", "title": "olive barn jacket with loafers <script>",
             "created_at": (AS_OF - timedelta(days=i % 30)).isoformat()} for i in range(60)]
    src = tmp_path / "posts.jsonl"
    src.write_text("\n".join(json.dumps(r) for r in rows))
    root = ["--root", str(tmp_path)]
    assert main(root + ["import", str(src)]) == 0
    assert main(root + ["analyze", "--as-of", AS_OF.isoformat()]) == 0
    assert main(root + ["build"]) == 0
    snapshot = json.loads((tmp_path / "data" / "latest.json").read_text())
    assert snapshot["outfits"][0]["hero"]["item"] == "barn jacket"
    assert (tmp_path / "data" / "snapshots" / "trends_20261129.json").exists()
    html = (tmp_path / "index.html").read_text()
    assert "barn jacket" in html and "<script>" not in html


def test_analyze_without_posts_fails(tmp_path):
    assert main(["--root", str(tmp_path), "analyze"]) == 1
