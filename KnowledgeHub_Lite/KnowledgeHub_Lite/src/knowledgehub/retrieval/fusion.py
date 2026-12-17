def reciprocal_rank_fusion(
    dense_results,
    bm25_results,
    k=60,
    top_k=8
):
    scores = {}
    documents = {}

    for results in [dense_results, bm25_results]:

        for rank, doc in enumerate(results, start=1):

            chunk_id = doc["chunk_id"]

            scores[chunk_id] = (
                scores.get(chunk_id, 0)
                + 1 / (k + rank)
            )

            documents[chunk_id] = doc

    ranked_ids = sorted(
        scores,
        key=scores.get,
        reverse=True
    )

    return [
        {
            **documents[chunk_id],
            "rrf_score": scores[chunk_id]
        }
        for chunk_id in ranked_ids[:top_k]
    ]