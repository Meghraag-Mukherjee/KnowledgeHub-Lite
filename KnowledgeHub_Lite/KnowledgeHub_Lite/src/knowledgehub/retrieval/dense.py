from knowledgehub.ingestion.indexer import get_vectorstore
from knowledgehub.retrieval.filters import build_filters


def dense_search(
    query,
    top_k=8,
    source_types=None,
    role="claims_officer",
    effective_date=None
):

    db = get_vectorstore()

    filters = build_filters(
        role=role,
        source_types=source_types,
        effective_date=effective_date
    )

    # Retrieve candidates with supported ChromaDB filters
    results = db.similarity_search_with_score(
        query,
        k=db._collection.count() if effective_date else top_k,
        filter=filters
    )

    passages = []

    for doc, score in results:

        if effective_date:
            doc_date = doc.metadata.get("effective_date")

            if not doc_date or doc_date > effective_date:
                continue

        passages.append({
            "chunk_id": doc.id,
            "content": doc.page_content,
            "metadata": doc.metadata,
            "score": float(score)
        })

        if len(passages) >= top_k:
            break

    return passages