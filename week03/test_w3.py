import unittest

from w3 import Document, SearchIndex, cosine_similarity, load_documents, vectorize
from pathlib import Path


class WeekThreeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.documents = load_documents(Path(__file__).parent / "fixtures" / "workshops.csv")

    def test_eight_records_have_metadata_and_top_three(self):
        index = SearchIndex(self.documents)
        self.assertEqual(len(index), 8)
        results = index.search("Python programming", top_k=3)
        self.assertEqual(results[0]["record_id"], "W01")
        self.assertEqual(len(results), 3)
        self.assertIn("category", results[0])
        self.assertIn("date", results[0])
        self.assertGreaterEqual(results[0]["score"], results[1]["score"])

    def test_synonym_misspelling_and_zero_vector(self):
        index = SearchIndex(self.documents)
        self.assertEqual(index.search("coding class", top_k=1)[0]["record_id"], "W01")
        self.assertEqual(index.search("scholarhsip", top_k=1)[0]["record_id"], "W08")
        self.assertEqual(cosine_similarity(CounterLike(), vectorize("anything")), 0.0)

    def test_upsert_and_delete(self):
        index = SearchIndex(self.documents)
        replacement = Document("W03", "Updated Python Lab", "technology", "2026-04-12", "Python charts and data analysis.")
        index.upsert(replacement)
        self.assertEqual(len(index), 8)
        self.assertEqual(index.search("Python charts", top_k=1)[0]["record_id"], "W03")
        self.assertTrue(index.delete("W08"))
        self.assertFalse(any(item["record_id"] == "W08" for item in index.search("scholarship", top_k=8)))
        self.assertFalse(index.delete("missing"))

    def test_empty_query_and_cosine_example(self):
        with self.assertRaises(ValueError):
            SearchIndex(self.documents).search("   ")
        self.assertAlmostEqual(cosine_similarity(vectorize("x"), vectorize("x y")), 0.707106, places=5)


class CounterLike(dict):
    pass


if __name__ == "__main__":
    unittest.main()
