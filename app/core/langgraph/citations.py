"""Number retrieved sources for the model and drop markers that have no source."""

from __future__ import annotations

import re
from typing import Any

_MARKER_RE = re.compile(r"\[(\d+)\]")


def format_numbered_sources(citations: list[dict[str, Any]], start: int = 1) -> str:
    """Return model-visible source blocks numbered from ``start``."""
    blocks: list[str] = []
    for offset, citation in enumerate(citations):
        index = start + offset
        filename = str(citation.get("filename") or "unknown")
        page_number = citation.get("page_number")
        header = f"[{index}] {filename}"
        if page_number is not None:
            header = f"{header} · page {page_number}"
        body = str(citation.get("content") or citation.get("snippet") or "").strip()
        blocks.append(f"{header}\n{body}" if body else header)
    return "\n\n".join(blocks)


def strip_invalid_citation_markers(answer: str, citation_count: int) -> str:
    """Remove [n] markers that do not point at a real citation."""

    def _keep(match: re.Match[str]) -> str:
        number = int(match.group(1))
        if 1 <= number <= citation_count:
            return match.group(0)
        return ""

    return _MARKER_RE.sub(_keep, answer)
