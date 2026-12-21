"""Citation numbering and marker sanitizing for agent answers."""

from app.core.langgraph.citations import (
    format_numbered_sources,
    strip_invalid_citation_markers,
)


def test_format_numbered_sources_includes_page_when_present() -> None:
    text = format_numbered_sources(
        [
            {
                "filename": "vacation.txt",
                "page_number": None,
                "snippet": "Employees receive 21 paid vacation days each year.",
            },
            {
                "filename": "policy.pdf",
                "page_number": 4,
                "snippet": "Requests must be approved by a manager.",
            },
        ]
    )
    assert "[1] vacation.txt" in text
    assert "Employees receive 21 paid vacation days each year." in text
    assert "[2] policy.pdf · page 4" in text


def test_format_numbered_sources_prefers_full_chunk_text() -> None:
    text = format_numbered_sources(
        [
            {
                "filename": "handbook.txt",
                "page_number": None,
                "snippet": "Policy background only.",
                "content": "Policy background only. The vault combination is TAILCODE-77.",
            }
        ]
    )
    assert "TAILCODE-77" in text
    assert "[1] handbook.txt" in text


def test_format_numbered_sources_can_continue_after_earlier_sources() -> None:
    text = format_numbered_sources(
        [
            {
                "filename": "handbook-b.txt",
                "page_number": None,
                "snippet": "Beta phrase is recorded.",
            }
        ],
        start=3,
    )
    assert "[3] handbook-b.txt" in text
    assert "[1]" not in text


def test_strip_invalid_citation_markers_keeps_only_real_sources() -> None:
    answer = "Staff get 21 days [1]. Ignore this [9] and [0]."
    cleaned = strip_invalid_citation_markers(answer, citation_count=1)
    assert cleaned == "Staff get 21 days [1]. Ignore this  and ."
