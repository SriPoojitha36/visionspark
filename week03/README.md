# Week 3: Semantic Document Search Engine

This project implements the required offline lexical vector-search baseline for eight fictional workshop descriptions. Each record has a stable ID, title, category, date, and searchable description.

## Run

From the repository root:

```bash
python3 week03/w3.py
python3 -m unittest discover -s week03 -p 'test_*.py'
```

No third-party dependencies are required. The baseline uses `Counter` word vectors and exact in-memory search, so no API key, model download, database, or internet connection is needed.

## Implementation

The pipeline is:

```text
CSV records -> normalized Counter vectors -> SearchIndex -> cosine scores -> top three IDs
```

`SearchIndex.upsert()` inserts or replaces a record under a stable ID. `delete()` removes it. `cosine_similarity()` returns `0.0` for a zero vector because its angle is undefined. Search applies a simple `0.20` display threshold; an out-of-domain query may still return candidates, but it is marked `display: false` when its best score is below the threshold.

`fixtures/queries.csv` contains six independent cases: exact match, synonym/paraphrase, deliberate misspelling, category query, rare course-topic query, and an unrelated query. `evaluation.csv` records actual test outcomes after execution.

## Embedding and vector-store boundary

This submission intentionally keeps lexical `Counter` vectors separate from learned embeddings. An optional learned implementation may use OpenAI, Gemini, or Sentence Transformers, but it must record the model ID and vector dimension and rebuild the index rather than mixing vectors from different models. FAISS is an index library, Chroma is a local/persistent vector store, and Pinecone is a hosted service; none is required for this eight-record baseline.

## Known limitations

The lexical baseline is not genuine semantic understanding. It can miss paraphrases, and the small alias table only handles the demonstrated synonym and misspelling. The display threshold is illustrative and needs evaluation on a larger corpus. Exact search is O(n) in the number of records and is intended for this small teaching dataset.
