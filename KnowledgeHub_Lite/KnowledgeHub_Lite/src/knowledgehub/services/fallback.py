def generation_fallback(documents):

    citations = []

    for doc in documents:
        metadata = doc["metadata"]

        citations.append({
            "chunk_id": doc["chunk_id"],
            "document_id": metadata.get("document_id"),
            "source_type": metadata.get("source_type"),
            "page": metadata.get("page"),
            "section": metadata.get("section")
        })

    return {
        "answer": (
            "Answer generation is temporarily unavailable. "
            "Relevant source passages are provided for human review."
        ),
        "citations": citations,
        "retrieved_chunks": documents,
        "abstained": True,
        "error_code": "GENERATION_UNAVAILABLE"
    }