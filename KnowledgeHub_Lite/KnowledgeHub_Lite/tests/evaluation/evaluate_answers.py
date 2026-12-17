import os
import re
import json
from pathlib import Path

from dotenv import load_dotenv
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser

from knowledgehub.rag.chain import ask_knowledgehub


# Load environment variables
ROOT = Path(__file__).resolve().parents[2]
load_dotenv(ROOT / ".env", override=True)


# 1. Citation Validity
def citation_validity(result):

    retrieved_ids = {
        doc["chunk_id"]
        for doc in result["retrieved_chunks"]
    }

    citations = result["citations"]

    if not citations:
        return 1.0 if result["abstained"] else 0.0

    valid = sum(
        citation.get("chunk_id") in retrieved_ids
        for citation in citations
    )

    return valid / len(citations)


# 2. Abstention Accuracy
def abstention_accuracy(result, expected_answerable):

    expected_abstained = not expected_answerable

    return int(
        result["abstained"] == expected_abstained
    )


# 3. Faithfulness Evaluation
def evaluate_faithfulness(result):

    if result["abstained"]:
        return None

    context = "\n\n".join(
        doc["content"]
        for doc in result["retrieved_chunks"]
    )

    prompt = ChatPromptTemplate.from_template("""
You are evaluating an AI-generated answer.

Determine whether every factual claim in the answer
is supported by the supplied context.

Do not use outside knowledge.

Context:
{context}

Answer:
{answer}

Return only one of these values:
1
0

1 means all factual claims are supported.
0 means at least one factual claim is unsupported.

Do not provide explanations.
""")

    llm = ChatGoogleGenerativeAI(
        model="gemini-3.5-flash-lite",
        temperature=0,
        google_api_key=os.environ["GOOGLE_API_KEY"]
    )

    chain = prompt | llm | StrOutputParser()

    score = chain.invoke({
        "context": context,
        "answer": result["answer"]
    }).strip()

    # Accept an exact score
    if score in ("0", "1"):
        return int(score)

    # Accept a final score after an explanation
    matches = re.findall(
        r"(?m)^\s*([01])\s*(?:-|$)",
        score
    )

    if matches:
        return int(matches[-1])

    raise ValueError(
        f"Unexpected faithfulness score: {score}"
    )


# 4. Complete Answer Evaluation
def evaluate_answers():

    path = Path(__file__).parent / "golden_questions.json"

    with open(path, encoding="utf-8") as f:
        questions = json.load(f)

    if not questions:
        raise ValueError("Golden question dataset is empty")

    citation_scores = []
    abstention_scores = []
    faithfulness_scores = []

    for item in questions:

        result = ask_knowledgehub(
            question=item["question"],
            retrieval_mode="dense",
            top_k=5
        )

        citation = citation_validity(result)
        citation_scores.append(citation)

        abstention = abstention_accuracy(
            result,
            item["answerable"]
        )
        abstention_scores.append(abstention)

        faithfulness = evaluate_faithfulness(result)

        if faithfulness is not None:
            faithfulness_scores.append(faithfulness)

        print(f"\nQuestion: {item['id']}")
        print("Citation Validity:", citation)
        print("Abstention Accuracy:", abstention)
        print("Faithfulness:", faithfulness)

    print("\n========== FINAL RESULTS ==========")

    print(
        "Citation Validity:",
        round(
            sum(citation_scores) / len(citation_scores),
            4
        )
    )

    print(
        "Abstention Accuracy:",
        round(
            sum(abstention_scores) / len(abstention_scores),
            4
        )
    )

    print(
        "Faithfulness:",
        round(
            sum(faithfulness_scores) / len(faithfulness_scores),
            4
        ) if faithfulness_scores else "N/A"
    )


if __name__ == "__main__":
    evaluate_answers()