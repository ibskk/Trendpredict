"""Outfit image generation via the OpenAI Images API.

Images are written to disk rather than linked: the API's hosted URLs are signed and expire
within hours, which is why the original portfolio's images stopped loading.
"""

from __future__ import annotations

import base64
import hashlib
import logging
from pathlib import Path

import requests

log = logging.getLogger(__name__)

ENDPOINT = "https://api.openai.com/v1/images/generations"


class ImageError(RuntimeError):
    pass


def image_filename(prompt: str, model: str) -> str:
    return hashlib.sha256(f"{model}\n{prompt}".encode()).hexdigest()[:16] + ".png"


def generate_image(prompt: str, out_dir: Path, api_key: str, model: str, size: str,
                   session: requests.Session | None = None) -> Path:
    """Return the path of the image for this prompt, generating it only if not already on disk."""
    out_dir.mkdir(parents=True, exist_ok=True)
    path = out_dir / image_filename(prompt, model)
    if path.exists():
        return path

    http = session or requests.Session()
    payload = {"model": model, "prompt": prompt, "size": size, "n": 1}
    if model.startswith("dall-e"):
        payload["response_format"] = "b64_json"  # gpt-image models always return base64 and reject this field
    resp = http.post(ENDPOINT, json=payload, headers={"Authorization": f"Bearer {api_key}"}, timeout=180)
    if resp.status_code != 200:
        detail = resp.json().get("error", {}).get("message", "") if resp.headers.get("content-type", "").startswith("application/json") else ""
        raise ImageError(f"Image API HTTP {resp.status_code}: {detail}".strip())

    item = resp.json()["data"][0]
    if item.get("b64_json"):
        data = base64.b64decode(item["b64_json"])
    elif item.get("url"):
        download = http.get(item["url"], timeout=120)
        download.raise_for_status()
        data = download.content
    else:
        raise ImageError("Image API returned neither b64_json nor url")
    path.write_bytes(data)
    log.info("Generated %s", path)
    return path
