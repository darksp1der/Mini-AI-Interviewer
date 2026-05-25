import json
import os
from pathlib import Path
from time import sleep

import numpy as np
import voyageai
from dotenv import load_dotenv

load_dotenv()

voyage_client = voyageai.Client(api_key=os.getenv("VOYAGE_API_KEY"))
VOYAGE_MODEL = os.getenv("VOYAGE_MODEL", "voyage-3")

QA_PATH = Path(__file__).parent / "qa_pairs.json"


def cosine_similarity(a: list[float], b: list[float]) -> float:
    a, b = np.array(a), np.array(b)
    return float(np.dot(a, b) / (np.linalg.norm(a) * np.linalg.norm(b)))


def embed(texts: list[str], input_type: str) -> list[list[float]]:
    sleep(25)
    result = voyage_client.embed(texts, model=VOYAGE_MODEL, input_type=input_type)
    return result.embeddings


def score_qa_pairs(topic: str, pairs: list[dict]) -> list[dict]:
    questions = [p["question"] for p in pairs]
    answers = [p["answer"] for p in pairs]

    q_embeddings = embed(questions, input_type="query")
    a_embeddings = embed(answers, input_type="document")

    scored = []
    for pair, q_emb, a_emb in zip(pairs, q_embeddings, a_embeddings, strict=True):
        scored.append(
            {
                "topic": topic,
                "question": pair["question"],
                "answer": pair["answer"],
                "quality": pair["quality"],
                "similarity": round(cosine_similarity(q_emb, a_emb), 4),
            }
        )
    return scored


def main():
    with open(QA_PATH) as f:
        qa_data = json.load(f)

    all_results = []
    for topic, pairs in qa_data.items():
        print(f"\n=== {topic.upper()} ===")
        results = score_qa_pairs(topic, pairs)
        for r in results:
            q_short = r["question"][:55]
            print(f"  [{r['quality']:>14}]  sim={r['similarity']:.4f}  Q: {q_short}...")
        all_results.extend(results)

    print("\n=== AVERAGE SIMILARITY BY QUALITY ===")
    for quality in ("on_point", "partly_on_point", "not_on_point"):
        scores = [r["similarity"] for r in all_results if r["quality"] == quality]  # noqa: E501
        if scores:
            avg = sum(scores) / len(scores)
            print(f"  {quality:>16}: {avg:.4f}  (n={len(scores)})")


if __name__ == "__main__":
    main()
