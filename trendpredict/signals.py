"""Shared signal envelope. Evidence grades describe the literature, not a score."""

from __future__ import annotations

from datetime import datetime, timezone


def utc_now() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


def envelope(
    *,
    signal_id: str,
    signal_class: str,
    evidence: str,
    predicts: str,
    lead_time: str,
    source_name: str,
    source_url: str,
    mode: str,
    reading: dict,
    note: str,
    error: str | None = None,
) -> dict:
    if evidence not in {"proven", "plausible", "folklore"}:
        raise ValueError(f"unknown evidence grade: {evidence}")
    if mode not in {"live", "sample"}:
        raise ValueError(f"unknown mode: {mode}")
    return {
        "id": signal_id,
        "signal_class": signal_class,
        "evidence": evidence,
        "predicts": predicts,
        "lead_time": lead_time,
        "source_name": source_name,
        "source_url": source_url,
        "mode": mode,
        "reading": reading,
        "note": note,
        "error": error,
        "fetched_at": utc_now(),
    }
