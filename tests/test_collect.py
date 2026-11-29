import json

import pytest

from trendpredict.collect import CollectError, RedditClient, load_jsonl, parse_listing


def listing(ids, after=None):
    children = [{"kind": "t3", "data": {"id": i, "subreddit": "streetwear", "title": f"post {i}", "selftext": "",
                                         "permalink": f"/r/streetwear/{i}", "score": 5, "num_comments": 1,
                                         "created_utc": 1_764_000_000}} for i in ids]
    children.append({"kind": "t3", "data": {"id": "pin", "stickied": True, "created_utc": 0}})
    return {"data": {"children": children, "after": after}}


class FakeResponse:
    def __init__(self, status, body=None, headers=None):
        self.status_code, self._body, self.headers = status, body, headers or {}

    def json(self):
        return self._body


class FakeSession:
    def __init__(self, responses):
        self.responses, self.headers, self.calls = list(responses), {}, []

    def get(self, url, params=None, headers=None, timeout=None):
        self.calls.append((url, dict(params)))
        return self.responses.pop(0)


def test_parse_skips_stickied():
    posts, after = parse_listing(listing(["a", "b"], after="t3_b"))
    assert [p.id for p in posts] == ["reddit_a", "reddit_b"] and after == "t3_b"
    assert posts[0].source == "r/streetwear"


def test_fetch_paginates_and_retries(monkeypatch):
    monkeypatch.setattr("trendpredict.collect.time.sleep", lambda s: None)
    fake = FakeSession([FakeResponse(429, headers={"Retry-After": "0"}),
                        FakeResponse(200, listing(["a", "b"], "t3_b")),
                        FakeResponse(200, listing(["c"]))])
    posts = RedditClient("ua", session=fake).fetch("streetwear", "top:month", 10)
    assert [p.id for p in posts] == ["reddit_a", "reddit_b", "reddit_c"]
    assert fake.calls[0][1]["t"] == "month"
    assert fake.calls[-1][1]["after"] == "t3_b"
    assert fake.calls[0][0] == "https://www.reddit.com/r/streetwear/top.json"


def test_fetch_raises_on_forbidden():
    with pytest.raises(CollectError):
        RedditClient("ua", session=FakeSession([FakeResponse(403)])).fetch("x")


def test_load_jsonl(tmp_path):
    path = tmp_path / "posts.jsonl"
    path.write_text(json.dumps({"id": "1", "source": "tiktok", "title": "barn jacket",
                                "created_at": "2026-11-20T10:00:00Z"}) + "\n\n")
    [post] = load_jsonl(path)
    assert post.created_at.tzinfo is None and post.created_at.hour == 10
    path.write_text('{"id": "1"}\n')
    with pytest.raises(CollectError, match="posts.jsonl:1"):
        load_jsonl(path)
