import json
from pathlib import Path

from knowledgehub.retrieval.dense import dense_search
from knowledgehub.retrieval.lexical import bm25_search
from knowledgehub.retrieval.fusion import reciprocal_rank_fusion
from knowledgehub.retrieval.reranker import rerank_documents


def recall_at_5(results, expected_ids):

    retrieved = {
        item["metadata"].get("document_id")
        for item in results[:5]
    }

    expected = set(expected_ids)

    if not expected:
        return 0.0

    return len(retrieved & expected) / len(expected)


def reciprocal_rank(results, expected_ids):

    for rank, item in enumerate(results, start=1):

        doc_id = item["metadata"].get("document_id")

        if doc_id in expected_ids:
            return 1 / rank

    return 0.0


def evaluate():

    path = (
        Path(__file__).parent
        / "golden_questions.json"
    )

    with open(path, encoding="utf-8") as f:
        questions = json.load(f)

    scores = {
        "dense": [],
        "bm25": [],
        "hybrid": [],
        "reranked": []
    }

    for item in questions:

        if not item["answerable"]:
            continue

        question = item["question"]
        expected = item["expected_source_ids"]

        if not expected:
            raise ValueError(
                f"Missing expected sources for {item['id']}"
            )

        dense = dense_search(question, 8)

        bm25 = bm25_search(question, 8)

        hybrid = reciprocal_rank_fusion(
            dense,
            bm25,
            k=60,
            top_k=8
        )

        reranked = rerank_documents(
            question,
            hybrid,
            top_k=5
        )

        configurations = {
            "dense": dense,
            "bm25": bm25,
            "hybrid": hybrid,
            "reranked": reranked
        }

        for name, results in configurations.items():

            scores[name].append({
                "recall": recall_at_5(
                    results,
                    expected
                ),
                "rr": reciprocal_rank(
                    results[:5],
                    expected
                )
            })

    for name, values in scores.items():

        if not values:
            continue

        recall = sum(
            x["recall"] for x in values
        ) / len(values)

        mrr = sum(
            x["rr"] for x in values
        ) / len(values)

        print(f"\n{name.upper()}")
        print("Recall@5:", round(recall, 4))
        print("MRR@5:", round(mrr, 4))


if __name__ == "__main__":
    evaluate()