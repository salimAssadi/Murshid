"""Reciprocal Rank Fusion for hybrid retrieval."""

from __future__ import annotations


def reciprocal_rank_fusion(
    *,
    dense_ids: list[int],
    sparse_ids: list[int],
    k: int = 60,
) -> list[int]:
    """Merge two ranked id lists without assuming shared score scales."""
    scores: dict[int, float] = {}
    for rank, chunk_id in enumerate(dense_ids, start=1):
        scores[chunk_id] = scores.get(chunk_id, 0.0) + 1.0 / (k + rank)
    for rank, chunk_id in enumerate(sparse_ids, start=1):
        scores[chunk_id] = scores.get(chunk_id, 0.0) + 1.0 / (k + rank)
    return [
        chunk_id
        for chunk_id, _score in sorted(
            scores.items(),
            key=lambda item: (-item[1], item[0]),
        )
    ]


def rrf_scores(
    *,
    dense_ids: list[int],
    sparse_ids: list[int],
    k: int = 60,
) -> dict[int, float]:
    scores: dict[int, float] = {}
    for rank, chunk_id in enumerate(dense_ids, start=1):
        scores[chunk_id] = scores.get(chunk_id, 0.0) + 1.0 / (k + rank)
    for rank, chunk_id in enumerate(sparse_ids, start=1):
        scores[chunk_id] = scores.get(chunk_id, 0.0) + 1.0 / (k + rank)
    return scores
