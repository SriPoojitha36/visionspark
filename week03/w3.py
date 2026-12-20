"""Week 3 semantic-search teaching baseline using lexical Counter vectors."""

from __future__ import annotations

import csv
import json
import math
import re
from collections import Counter
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Iterable


TOKEN_PATTERN = re.compile(r"[a-z0-9]+")
STOPWORDS = {"a", "an", "and", "can", "do", "for", "how", "i", "in", "is", "the", "to", "where"}
ALIASES = {
    "coding": "programming",
    "code": "programming",
    "program": "programming",
    "classes": "class",
    "class": "programming",
    "course": "programming",
    "courses": "programming",
    "exams": "exam",
    "revise": "revision",
    "timetable": "schedule",
    "timings": "hours",
    "opening": "hours",
    "scholarhsip": "scholarship",  # deliberate misspelling fixture
}


@dataclass(frozen=True)
class Document:
    record_id: str
    title: str
    category: str
    date: str
    description: str


def tokens(text: str) -> list[str]:
    return [ALIASES.get(token, token) for token in TOKEN_PATTERN.findall(text.casefold()) if token not in STOPWORDS]


def vectorize(text: str) -> Counter[str]:
    return Counter(tokens(text))


def cosine_similarity(left: Counter[str], right: Counter[str]) -> float:
    """Return 0 for a zero vector because its angle is undefined."""
    if not left or not right:
        return 0.0
    dot = sum(value * right.get(key, 0) for key, value in left.items())
    left_norm = math.sqrt(sum(value * value for value in left.values()))
    right_norm = math.sqrt(sum(value * value for value in right.values()))
    if left_norm == 0 or right_norm == 0:
        return 0.0
    return dot / (left_norm * right_norm)


class SearchIndex:
    """Small exact in-memory index; records keep source metadata beside vectors."""

    def __init__(self, documents: Iterable[Document] = ()) -> None:
        self._records: dict[str, tuple[Document, Counter[str]]] = {}
        for document in documents:
            self.upsert(document)

    def upsert(self, document: Document) -> None:
        if not document.record_id.strip():
            raise ValueError("record_id must be nonempty")
        self._records[document.record_id] = (document, vectorize(document.description))

    def delete(self, record_id: str) -> bool:
        return self._records.pop(record_id, None) is not None

    def search(self, query: str, top_k: int = 3) -> list[dict[str, object]]:
        if not query.strip():
            raise ValueError("query must be nonempty")
        if top_k <= 0:
            raise ValueError("top_k must be positive")
        query_vector = vectorize(query)
        results = []
        for document, vector in self._records.values():
            score = cosine_similarity(query_vector, vector)
            results.append({
                "record_id": document.record_id,
                "title": document.title,
                "category": document.category,
                "date": document.date,
                "score": round(score, 6),
            })
        return sorted(results, key=lambda item: (-item["score"], item["record_id"]))[:top_k]

    def __len__(self) -> int:
        return len(self._records)


def load_documents(path: Path) -> list[Document]:
    with path.open(encoding="utf-8", newline="") as stream:
        return [Document(**row) for row in csv.DictReader(stream)]


def search_outcomes(index: SearchIndex, queries: list[dict[str, str]]) -> list[dict[str, object]]:
    outcomes = []
    for item in queries:
        results = index.search(item["query"])
        top_score = results[0]["score"] if results else 0.0
        outcomes.append({
            "case": item["case"],
            "query": item["query"],
            "expected_id": item["expected_id"],
            "top_id": results[0]["record_id"] if results else None,
            "top_score": top_score,
            "display": bool(top_score >= 0.20),
            "top_three": [result["record_id"] for result in results],
        })
    return outcomes


def main() -> None:
    base = Path(__file__).parent
    documents = load_documents(base / "fixtures" / "workshops.csv")
    index = SearchIndex(documents)
    queries = list(csv.DictReader((base / "fixtures" / "queries.csv").open(encoding="utf-8", newline="")))
    outcomes = search_outcomes(index, queries)
    print(json.dumps({"index_size": len(index), "results": outcomes}, indent=2))

    updated = Document("W03", "Python Data Analysis Lab", "technology", "2026-04-12", "Hands-on Python programming and data analysis with tables and charts.")
    index.upsert(updated)
    print("UPDATED W03:", index.search("Python charts", top_k=1)[0]["record_id"])
    index.delete("W08")
    print("DELETED W08 PRESENT:", any(result["record_id"] == "W08" for result in index.search("scholarship", top_k=3)))


if __name__ == "__main__":
    main()
