# Torah-wide TF-IDF and matching edges

Find words with the same numerical gematria value while filtering their relationships by the distinctiveness of that value in the textual context. The published features are generated using BHSA 2021 and the existing `gem_hechrechi_full_ketiv_ident` and `gem_full_start_ketiv` files. The original 36 features are unchanged.

## Published configuration

- Corpus: all five Torah books (Genesis through Deuteronomium) combined.
- Document: verse. The term is the numerical gematria value, not a lexeme.
- Representation: reconstructed full ketiv words; each group is represented by its first BHSA word slot.
- Method: Mispar Hechrechi, identity transformation.
- Include identical spellings and matches within the same verse or across verses, books and parashot.
- Both unrounded endpoint TF-IDF scores must be at least 0.50. No self-connections.
- A relationship is stored in both directions as an integer weighted edge.

## Scores

For value `g` and document `d`, let `c(g,d)` be its count in the document, `T(d)` the number of positive-valued tokens in that document, `DF(g)` the number of Torah documents containing it, and `N` the total number of Torah documents (including empty ones).

```text
TF(g,d)    = c(g,d) / T(d)
IDF(g)     = 1 + ln((N + 1) / (DF(g) + 1))
TF-IDF(g,d) = TF(g,d) * IDF(g)
weight(a,b) = round(1000 * min(TF-IDF(a), TF-IDF(b)))
```

Zero and unavailable values are not terms; they are also excluded from the TF denominator. For complete full words, only the first slot is counted. Score features are available on every positive-valued representative, including those below the cutoff. The node feature `DF` is a plain integer count; IDF, TF-IDF, and edge weights are scaled by 1,000 and rounded to the nearest integer (ties to even). Cutoff comparison takes place before rounding. No TF-IDF scores are stored outside the Torah.

The 0.50 cutoff is an exploratory choice. TF-IDF measures how distinctive a number is in a document relative to the Torah; it does not measure significance, lexical similarity, or intentional gematria usage. Repeated values within a verse and short verses can increase the score. Scores from different document units have different distributions and require separate cutoff calibration.

## Actual coverage

| Metric | Count |
|---|---:|
| Torah verses | 5,853 |
| Positive-valued reconstructed full words | 79,886 |
| Distinct positive gematria values | 1,033 |
| Possible pairs without a cutoff | 20,633,459 |
| Qualifying nodes at 0.50 | 15,112 |
| Nodes with at least one edge | 15,016 |
| Unique undirected pairs | 267,485 |
| Stored directed edges | 534,970 |

See the [feature catalogue](features.md#torah-wide-tf-idf-and-matching-edges) and [provenance manifest](../provenance/2021/torah-edges.json).

## Query the published edges

After obtaining the BHSA and gematria directories as described in [Getting started](getting-started.md), load the edge and supporting features alongside BHSA:

```python
from tf.fabric import Fabric

api = Fabric(locations=[str(source), str(addon)]).load(
    "gem_match_hechrechi_full_ketiv_torah "
    "gem_tfidf_hechrechi_full_ketiv_torah "
    "gem_hechrechi_full_ketiv_ident gem_text_full_ketiv gem_full_start_ketiv"
)
F, E, T = api.F, api.E, api.T
node = 1  # first full written word in Genesis 1:1, value 913
node = F.gem_full_start_ketiv.v(node)

for other, weight in sorted(E.gem_match_hechrechi_full_ketiv_torah.f(node),
                            key=lambda pair: -pair[1]):
    print(T.sectionFromNode(other), F.gem_text_full_ketiv.v(other),
          F.gem_hechrechi_full_ketiv_ident.v(other), weight / 1000)
```

Outgoing edges already include every neighbour: each pair is stored both ways. To count unique pairs while iterating the entire edge feature, count only entries with `source_node < target_node`.

## Generate other combinations

Run from the repository root with the dependencies installed. The generator reads precomputed gematria from `tf/2021` by default, uses the pinned BHSA source, and writes four TF features and an external provenance manifest. It refuses to overwrite an existing destination.

```console
python -m gematria_tf.torah_edges --preflight
python -m gematria_tf.torah_edges --output output/torah-edges/2021
python -m gematria_tf.torah_edges --preflight --cutoff 0.75 --different-spelling --scope across-book
python -m gematria_tf.torah_edges --method gadol --representation lexeme --cutoff 0.75 --output output/gadol-edges/2021
```

| Option | Effect |
|---|---|
| `--method` | `hechrechi`, `gadol`, `sidduri`, `katan`, `katan_mispari` |
| `--representation` | `full` (default), `word` (BHSA slots), `lexeme` (dictionary spelling per word occurrence, not lex nodes) |
| `--reading` | `ketiv` (default), `qere`; lexeme values are shared |
| `--document` | `verse` (default), `chapter`, `parasha`; IDF always uses all Torah documents of the chosen unit |
| `--cutoff` | Minimum raw TF-IDF at both endpoints (default 0.50) |
| `--different-spelling` | Exclude pairs whose normalized input spelling is identical |
| `--scope` | `all` (default), `within-book`, `across-book`, `within-parasha`, `across-parasha` |
| `--parasha-features` | Directory containing BHSaddons `parashanum.tf`; required for parasha options; all Torah verses must have valid portion numbers 1–54 |
| `--max-pairs` | Generation safety limit (default 1,000,000 undirected pairs); preflight reports counts even above that limit |
| `--gematria` | Input directory with complete identity-transformed, all-language gematria features for pinned BHSA |
| `--output` | New/empty destination; required for export |
| `--preflight` | Exact graph-size calculation without writing features |
| `--fetch` | Fetch pinned BHSA through Text-Fabric if needed |

The parasha option uses the existing BHSaddons verse annotations rather than inferring boundaries. If the feature directory is read-only, copy `parashanum.tf` to a writable input directory so TF can create its cache. A chapter or parasha document unit adds `_chapter` or `_parasha` to the feature names. Different cutoffs and edge scopes keep the same names for the same method/representation/document unit; keep each variant in a separate directory and load only one at a time. The metadata and manifest record the selected settings.
