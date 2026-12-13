"""A labelled set of real headline pairs, and the run that scores them.

labelled_pairs.json holds 53 pairs of real headlines taken from this reader's
own corpus: every candidate pair above 0.15 similarity at build time, plus 12
random cross-source pairs as easy negatives. Each pair was labelled by hand
(`same: true` means a reader would expect the two to appear as one story).

/api/eval/clustering rebuilds the TF-IDF space from the live corpus on every
call and applies the same merge rule the clustering uses, so the numbers shown
on /method are always the result of an execution against current data.
"""

import json
from pathlib import Path
from typing import Dict, List

from . import config, db
from .cluster import pair_score
from .text import build_tfidf, cosine, document_terms

LABELS_PATH = Path(__file__).with_name("labelled_pairs.json")


def load_labels() -> List[Dict]:
    if not LABELS_PATH.exists():
        return []
    return json.loads(LABELS_PATH.read_text())


def evaluate(threshold: float = None) -> Dict:
    threshold = config.CLUSTER_THRESHOLD if threshold is None else threshold
    labels = load_labels()
    if not labels:
        return {"available": False, "detail": "no labelled pairs are bundled"}

    rows = db.articles_since(config.FEED_WINDOW_DAYS)
    docs = [document_terms(row["title"], row["summary"]) for row in rows]
    for pair in labels:
        docs.append(document_terms(pair["a"], pair.get("a_summary", "")))
        docs.append(document_terms(pair["b"], pair.get("b_summary", "")))
    vectors, _ = build_tfidf(docs)
    counts = [sum(doc.values()) for doc in docs]
    offset = len(rows)

    results = []
    tp = fp = tn = fn = 0
    for index, pair in enumerate(labels):
        left, right = offset + index * 2, offset + index * 2 + 1
        score = cosine(vectors[left], vectors[right])
        predicted = pair_score(vectors[left], vectors[right], counts[left], counts[right], threshold)
        actual = bool(pair["same"])
        if predicted and actual:
            tp += 1
        elif predicted and not actual:
            fp += 1
        elif not predicted and actual:
            fn += 1
        else:
            tn += 1
        results.append(
            {
                "a": pair["a"],
                "b": pair["b"],
                "a_source": pair.get("a_source", ""),
                "b_source": pair.get("b_source", ""),
                "same_story": actual,
                "similarity": round(score, 4),
                "predicted_same": predicted,
                "correct": predicted == actual,
            }
        )

    total = len(results)
    precision = tp / (tp + fp) if (tp + fp) else 0.0
    recall = tp / (tp + fn) if (tp + fn) else 0.0
    f1 = 2 * precision * recall / (precision + recall) if (precision + recall) else 0.0
    accuracy = (tp + tn) / total if total else 0.0

    return {
        "available": True,
        "threshold": threshold,
        "pairs": total,
        "positives": tp + fn,
        "negatives": tn + fp,
        "true_positive": tp,
        "false_positive": fp,
        "true_negative": tn,
        "false_negative": fn,
        "precision": round(precision, 4),
        "recall": round(recall, 4),
        "f1": round(f1, 4),
        "accuracy": round(accuracy, 4),
        "corpus_articles": len(rows),
        "results": results,
    }
