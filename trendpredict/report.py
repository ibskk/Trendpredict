from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path

from .analyze import Corpus, TermTrend
from .outfits import Outfit

SCHEMA_VERSION = 2


def build_snapshot(trends: dict[str, list[TermTrend]], corpus: Corpus, outfits: list[Outfit],
                   generated_at: datetime, window_days: int, baseline_days: int) -> dict:
    return {
        "schema_version": SCHEMA_VERSION,
        "generated_at": generated_at.isoformat(timespec="seconds") + "Z",
        "as_of": corpus.as_of.isoformat(timespec="seconds") + "Z",
        "window_days": window_days,
        "baseline_days": baseline_days,
        "corpus": {
            "recent_posts": corpus.recent_posts,
            "baseline_posts": corpus.baseline_posts,
            "sources": dict(sorted(corpus.sources.items(), key=lambda kv: -kv[1])),
        },
        "trends": {category: [t.to_dict() for t in items] for category, items in trends.items()},
        "outfits": [o.to_dict() for o in outfits],
    }


def write_snapshot(snapshot: dict, snapshot_dir: Path, latest_path: Path) -> Path:
    snapshot_dir.mkdir(parents=True, exist_ok=True)
    stamp = snapshot["as_of"][:10].replace("-", "")
    path = snapshot_dir / f"trends_{stamp}.json"
    text = json.dumps(snapshot, indent=2, ensure_ascii=False) + "\n"
    path.write_text(text, encoding="utf-8")
    latest_path.write_text(text, encoding="utf-8")
    return path


def load_snapshot(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))
