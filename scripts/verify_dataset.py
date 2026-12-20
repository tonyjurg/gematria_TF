"""Check the committed dataset's hashes and independently worked BHSA examples.

Run from the repository root after fetching BHSA: python scripts/verify_dataset.py
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from gematria_tf import __version__
from gematria_tf.bhsa import sha256, source_lock, source_directory, validate_source
from gematria_tf.torah_edges import SCALE, collect, eligible_groups, pair_count, feature_names
from tf.fabric import Fabric


def main():
    output = Path("tf/2021").resolve()
    source = source_directory()
    manifest = json.loads((Path("provenance/2021/manifest.json")).read_text(encoding="utf-8"))
    # Generator source hashes describe the historical generation, not later loader edits.
    assert manifest["source"] == source_lock() == validate_source(source)
    assert manifest["wordCount"] == 426590
    assert manifest["limit"] is None
    assert manifest["roundTripVerified"]
    assert manifest["generatorVersion"] == __version__
    assert manifest["featureNameVersion"] == 2
    edge_manifest = json.loads(Path("provenance/2021/torah-edges.json").read_text(encoding="utf-8"))
    assert edge_manifest["roundTripVerified"]
    assert edge_manifest["inputs"]["bhsa"] == manifest["source"]
    assert set(manifest["features"]).isdisjoint(edge_manifest["features"])
    assert set(manifest["features"]) | set(edge_manifest["features"]) == {p.name for p in output.glob("*.tf") if p.is_file()}
    for name, expected in manifest["features"].items():
        assert sha256(output / name) == expected, name
    for name, expected in (edge_manifest["features"] | edge_manifest["inputs"]["gematria"]).items():
        assert sha256(output / name) == expected, name
    names = "gem_hechrechi_full_ketiv_ident gem_hechrechi_word_ketiv_ident gem_hechrechi_word_qere_ident gem_full_start_ketiv gem_qere_error"
    api = Fabric(locations=[str(source), str(output)], silent="deep").load(names, silent="deep")
    assert api
    F = api.F
    assert [F.gem_hechrechi_full_ketiv_ident.v(n) for n in (1, 3, 4, 5, 6, 8, 10)] == [913, 203, 86, 401, 395, 407, 296]
    assert sum(F.gem_hechrechi_full_ketiv_ident.v(n) for n in range(1, 12) if F.gem_full_start_ketiv.v(n) == n) == 2701
    assert F.gem_hechrechi_word_ketiv_ident.v(194) == 106
    assert F.gem_hechrechi_full_ketiv_ident.v(194) == 136
    assert F.gem_hechrechi_word_ketiv_ident.v(3897) == 102
    assert F.gem_hechrechi_word_qere_ident.v(3897) == 106
    assert F.gem_hechrechi_word_ketiv_ident.v(17278) == 213
    assert F.gem_hechrechi_word_ketiv_ident.v(322495) == 120
    assert F.gem_hechrechi_word_qere_ident.v(322495) is None
    assert "U+0039" in F.gem_qere_error.v(322495)
    print("All dataset checksums and independent BHSA examples verified")
    verify_edges(source, output, edge_manifest)


def verify_edges(source, output, manifest):
    names = feature_names("hechrechi", "full", "ketiv", "verse")
    value_name = "gem_hechrechi_full_ketiv_ident"
    api = Fabric(locations=[str(source), str(output)], silent="deep").load(
        ["book", "chapter", "verse", value_name, "gem_full_start_ketiv", *names.values()], silent="deep")
    assert api
    scores, _, _ = collect(api, value_name, "full", "ketiv", "verse", "all", False)
    groups = eligible_groups(scores, 0.5)
    qualifying = {n for nodes in groups.values() for n in nodes}
    assert manifest["metadata"]["cutoff"] == "0.5"
    summary = manifest["summary"]
    assert scores.document_count == summary["documents"] == 5853
    assert len(scores.values) == summary["positiveValueNodes"] == 79886
    assert len(scores.df) == summary["distinctValues"] == 1033
    assert len(qualifying) == summary["qualifyingNodes"] == 15112
    assert pair_count(groups) == summary["undirectedPairs"] == 267485
    assert dict(api.Fs(names["tfidf"]).items()) == {n: round(SCALE * score) for n, score in scores.tfidf.items()}
    assert dict(api.Fs(names["idf"]).items()) == {n: round(SCALE * scores.idf[g]) for n, g in scores.values.items()}
    assert dict(api.Fs(names["df"]).items()) == {n: scores.df[g] for n, g in scores.values.items()}
    edges = dict(api.Es(names["match"]).items())
    assert len(edges) == summary["connectedNodes"] == 15016
    assert sum(map(len, edges.values())) == summary["directedEdges"] == 534970
    for a, targets in edges.items():
        assert a in qualifying
        for b, w in targets.items():
            assert a != b and b in qualifying and scores.values[a] == scores.values[b]
            assert w == edges[b][a] == round(SCALE * min(scores.tfidf[a], scores.tfidf[b]))
    print("Verified every Torah TF-IDF score and all 534,970 directed gematria edges")


if __name__ == "__main__":
    main()
