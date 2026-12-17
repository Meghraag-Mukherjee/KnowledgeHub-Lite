from rank_bm25 import BM25Okapi

from knowledgehub.ingestion.indexer import get_vectorstore
from knowledgehub.retrieval.filters import can_access, build_filters


def bm25_search(
    query: str,
    top_k: int = 8,
    source_types=None,
    role="claims_officer",
    effective_date=None
):

    db = get_vectorstore()

    # Validate filters
    build_filters(
        role=role,
        source_types=source_types,
        effective_date=effective_date
    )

    data = db.get(
        include=["documents", "metadatas"]
    )

    records = []

    for chunk_id, text, metadata in zip(
        data["ids"],
        data["documents"],
        data["metadatas"]
    ):

        metadata = metadata or {}

        if not can_access(metadata, role):
            continue

        if source_types and metadata.get("source_type") not in source_types:
            continue

        # Apply date filtering only when requested
        if effective_date:
            doc_date = metadata.get("effective_date")

            if not doc_date or doc_date > effective_date:
                continue

        records.append({
            "chunk_id": chunk_id,
            "content": text,
            "metadata": metadata
        })

    if not records:
        return []

    tokenized = [
        record["content"].lower().split()
        for record in records
    ]

    bm25 = BM25Okapi(tokenized)

    scores = bm25.get_scores(
        query.lower().split()
    )

    ranked = sorted(
        range(len(records)),
        key=lambda i: scores[i],
        reverse=True
    )

    return [
        {
            **records[i],
            "score": float(scores[i])
        }
        for i in ranked[:top_k]
    ]