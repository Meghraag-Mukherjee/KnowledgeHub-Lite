import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]

BASELINE = ROOT / "tests/evaluation/baseline.json"
CURRENT = ROOT / "tests/evaluation/current_results.json"


def compare_results():

    with open(BASELINE, encoding="utf-8") as f:
        baseline = json.load(f)

    with open(CURRENT, encoding="utf-8") as f:
        current = json.load(f)

    for method in ["dense", "bm25", "hybrid_rrf"]:

        print("\nMethod:", method)

        for metric in ["recall_at_5", "mrr_at_5"]:

            old = baseline["retrieval"][method][metric]
            new = current["retrieval"][method][metric]

            difference = round(new - old, 4)

            print(
                metric,
                "Baseline:", old,
                "Current:", new,
                "Difference:", difference
            )


if __name__ == "__main__":
    compare_results()