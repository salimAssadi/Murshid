"""Phase 6: golden-set contract and deterministic scoring."""

import json
from pathlib import Path

from app.evals.scoring import score_case

GOLDEN = Path("evals/golden.json")


def test_golden_set_has_thirty_cases_and_required_categories() -> None:
    payload = json.loads(GOLDEN.read_text(encoding="utf-8"))
    cases = payload["cases"]
    assert len(cases) >= 30
    categories = {case["category"] for case in cases}
    assert {"knowledge", "refusal", "chat", "tools", "isolation"} <= categories
    ids = [case["id"] for case in cases]
    assert len(ids) == len(set(ids))


def test_missing_required_citation_fails_a_mandatory_case() -> None:
    result = score_case(
        {
            "id": "cite",
            "mandatory": True,
            "assertions": [{"key": "must_cite_file", "filename": "vacation.txt"}],
        },
        {
            "answer": "Employees receive 21 days.",
            "citations": [],
            "refused": False,
        },
    )
    assert result["passed"] is False
    assert result["failures"]


def test_cited_file_without_marker_fails_a_mandatory_case() -> None:
    result = score_case(
        {
            "id": "cite-marker",
            "mandatory": True,
            "assertions": [{"key": "must_cite_file", "filename": "vacation.txt"}],
        },
        {
            "answer": "Employees receive 21 days.",
            "citations": [{"filename": "vacation.txt"}],
            "refused": False,
        },
    )
    assert result["passed"] is False
    assert "missing valid citation marker" in result["failures"]
