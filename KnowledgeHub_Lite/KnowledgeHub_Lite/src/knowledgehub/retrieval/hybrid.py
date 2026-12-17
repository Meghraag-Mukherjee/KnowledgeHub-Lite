from knowledgehub.retrieval.dense import dense_search
from knowledgehub.retrieval.lexical import bm25_search
from knowledgehub.retrieval.fusion import reciprocal_rank_fusion
from knowledgehub.retrieval.cache import (
    get_cached_result,
    save_cached_result
)


def hybrid_search(
    query: str,
    source_types=None,
    top_k=5,
    role="claims_officer",
    effective_date=None
):

    cache_key = (
        query,
        tuple(sorted(source_types or [])),
        top_k,
        role,
        effective_date
    )

    cached = get_cached_result(cache_key)

    if cached is not None:
        return cached

    dense = dense_search(
        query,
        top_k=8,
        source_types=source_types,
        role=role,
        effective_date=effective_date
    )

    bm25 = bm25_search(
        query,
        top_k=8,
        source_types=source_types,
        role=role,
        effective_date=effective_date
    )

    fused = reciprocal_rank_fusion(
        dense,
        bm25,
        k=60,
        top_k=top_k
    )

    result = {
        "dense": dense,
        "bm25": bm25,
        "fused": fused
    }

    save_cached_result(cache_key, result)

    return result