from knowledgehub.rag.chain import ask_knowledgehub


def search_knowledge(
    query: str,
    source_types: list[str] | None = None,
    top_k: int = 5
) -> dict:

    return ask_knowledgehub(
        question=query,
        source_types=source_types,
        top_k=top_k,
        retrieval_mode="dense"
    )