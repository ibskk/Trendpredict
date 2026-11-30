"""Load checked-in fixtures used when a live source is blocked or a key is absent."""

from __future__ import annotations

import json
from pathlib import Path

_ROOT = Path(__file__).resolve().parents[1]
_SAMPLE_DIR = _ROOT / "data" / "samples"


def load_sample(name: str) -> dict:
    path = _SAMPLE_DIR / f"{name}.json"
    with path.open(encoding="utf-8") as handle:
        payload = json.load(handle)
    if not isinstance(payload, dict):
        raise ValueError(f"sample {name} must be a JSON object")
    payload.setdefault("illustrative", True)
    return payload
