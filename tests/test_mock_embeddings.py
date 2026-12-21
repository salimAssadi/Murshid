"""Mock embeddings must keep overlapping text closer than unrelated text."""

import math

from app.services.llm.service import LLMClient


def _cosine(left: list[float], right: list[float]) -> float:
    return sum(a * b for a, b in zip(left, right, strict=True))


def test_mock_embeddings_rank_related_text_above_unrelated_text() -> None:
    client = LLMClient()
    query, related, unrelated = client.embed_texts(
        [
            "How many vacation days do employees get?",
            "Employees receive 21 paid vacation days each year.",
            "The cafeteria menu changes every Monday.",
        ]
    )
    assert _cosine(query, related) > _cosine(query, unrelated)
    assert math.isclose(sum(value * value for value in query), 1.0, rel_tol=1e-6)
