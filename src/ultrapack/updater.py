"""Non-blocking GitHub Releases update checker."""

from __future__ import annotations

import json
import urllib.error
import urllib.request
from dataclasses import dataclass
from typing import Optional

from .constants import RELEASES_API_URL, RELEASES_PAGE_URL, VERSION


@dataclass
class UpdateResult:
    status: str  # "latest", "available", "offline"
    current_version: str
    latest_version: str = ""
    release_url: str = RELEASES_PAGE_URL
    notes: str = ""


def _parse_version(ver: str) -> tuple[int, ...]:
    cleaned = ver.strip().lstrip("vV").split("-")[0]
    parts = []
    for p in cleaned.split("."):
        try:
            parts.append(int(p))
        except ValueError:
            parts.append(0)
    return tuple(parts)


def check_for_updates(timeout: float = 4.0) -> UpdateResult:
    """Query GitHub Releases API safely without throwing on offline/404."""
    req = urllib.request.Request(
        RELEASES_API_URL,
        headers={
            "Accept": "application/vnd.github+json",
            "User-Agent": f"UltraPack/{VERSION}",
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            data = json.loads(resp.read().decode("utf-8", errors="replace"))
        tag = str(data.get("tag_name") or "").strip()
        if not tag:
            return UpdateResult(status="latest", current_version=VERSION, latest_version=VERSION)
        latest_clean = tag.lstrip("vV")
        html_url = str(data.get("html_url") or RELEASES_PAGE_URL)
        notes = str(data.get("body") or "")[:400]
        if _parse_version(latest_clean) > _parse_version(VERSION):
            return UpdateResult(
                status="available",
                current_version=VERSION,
                latest_version=latest_clean,
                release_url=html_url,
                notes=notes,
            )
        return UpdateResult(
            status="latest",
            current_version=VERSION,
            latest_version=latest_clean,
            release_url=html_url,
        )
    except (urllib.error.URLError, urllib.error.HTTPError, TimeoutError, Exception):
        return UpdateResult(status="offline", current_version=VERSION)
