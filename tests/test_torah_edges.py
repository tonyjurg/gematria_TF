"""Synthetic TF-IDF and weighted edge export checks (also runnable with unittest)."""

import math
import tempfile
import unittest
from itertools import combinations
from pathlib import Path

from tf.fabric import Fabric

from gematria_tf.torah_edges import (SCALE, SCOPES, build_edges, edge_manifest_path,
                                    eligible_groups, export, feature_names, pair_count,
                                    score_documents)


class TestTorahEdges(unittest.TestCase):
    def setUp(self):
        # Value 10 is repeated in a short document, present once in a long one,
        # and absent in the third and fourth. Value 20 only appears once.
        self.docs = [[1, 2, 3], [4, 5, 6, 7], [8, 9], []]
        self.values = {1: 10, 2: 10, 3: 20, 4: 10, 5: 30, 6: 30, 7: 30, 8: 0}
        self.scores = score_documents(self.docs, self.values)

    def test_tfidf_and_empty_or_invalid_values(self):
        s = self.scores
        self.assertEqual(s.document_count, 4)
        self.assertEqual(s.df, {10: 2, 20: 1, 30: 1})
        self.assertAlmostEqual(s.idf[10], 1 + math.log(5 / 3))
        self.assertAlmostEqual(s.tfidf[1], 2 / 3 * s.idf[10])
        self.assertAlmostEqual(s.tfidf[4], 1 / 4 * s.idf[10])
        self.assertNotIn(8, s.tfidf)
        self.assertNotIn(9, s.tfidf)
        with self.assertRaises(ValueError):
            score_documents([[1], [1]], {1: 10})

    def test_cutoff_uses_unrounded_scores(self):
        cutoff = self.scores.tfidf[4]
        self.assertIn(4, eligible_groups(self.scores, cutoff)[10])
        self.assertNotIn(4, eligible_groups(self.scores, cutoff + 0.000001)[10])
        for bad in (-1, float("nan"), float("inf")):
            with self.assertRaises(ValueError):
                eligible_groups(self.scores, bad)

    def test_edge_filters_and_preflight_against_brute_force(self):
        groups = eligible_groups(self.scores, 0)
        spellings = {1: "a", 2: "b", 3: "c", 4: "a", 5: "d", 6: "e", 7: "d"}
        contexts = {1: 1, 2: 1, 3: 1, 4: 2, 5: 1, 6: 2, 7: 2}
        for scope in SCOPES:
            for text in (None, spellings):
                with self.subTest(scope=scope, different_spelling=text is not None):
                    expected = {}
                    for a, b in combinations(self.scores.values, 2):
                        if self.scores.values[a] != self.scores.values[b]:
                            continue
                        if text is not None and text[a] == text[b]:
                            continue
                        if scope.startswith("within-") and contexts[a] != contexts[b]:
                            continue
                        if scope.startswith("across-") and contexts[a] == contexts[b]:
                            continue
                        weight = round(SCALE * min(self.scores.tfidf[a], self.scores.tfidf[b]))
                        expected[a, b] = expected[b, a] = weight
                    actual = build_edges(self.scores, groups, spellings=text, contexts=contexts, scope=scope)
                    self.assertEqual({(a, b): w for a, targets in actual.items() for b, w in targets.items()}, expected)
                    self.assertEqual(pair_count(groups, spellings=text, contexts=contexts, scope=scope), len(expected) // 2)

    def test_weighted_roundtrip_and_empty_edges(self):
        names = feature_names("hechrechi", "full", "ketiv", "verse")
        for cutoff in (0.5, 99):
            with self.subTest(cutoff=cutoff), tempfile.TemporaryDirectory() as root:
                dest = Path(root) / "tf" / "2021"
                edges = build_edges(self.scores, eligible_groups(self.scores, cutoff))
                manifest = export(dest, names, self.scores, edges, {}, {}, {})
                self.assertTrue(manifest["roundTripVerified"])
                self.assertTrue(edge_manifest_path(dest).is_file())
                api = Fabric(locations=str(dest), silent="deep").load(list(names.values()), silent="deep")
                self.assertEqual(dict(api.Es(names["match"]).items()), edges)
                self.assertEqual(api.Fs(names["df"]).v(1), 2)
                self.assertIsNone(api.Fs(names["tfidf"]).v(8))
                with self.assertRaises(ValueError):
                    export(dest, names, self.scores, edges, {}, {}, {})


if __name__ == "__main__":
    unittest.main()
