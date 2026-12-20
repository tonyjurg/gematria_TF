"""Torah-wide gematria TF-IDF scores and symmetric, weighted TF edges."""

import argparse
import json
import platform
from collections import Counter, defaultdict
from dataclasses import dataclass
from importlib.metadata import version
from itertools import combinations
from math import comb, isfinite, log
from pathlib import Path

from . import __version__
from .bhsa import fetch_source, sha256, source_directory, validate_source
from .calculator import METHODS
from .generator import manifest_path

TORAH = ("Genesis", "Exodus", "Leviticus", "Numeri", "Deuteronomium")
SCALE = 1000
SCOPES = ("all", "within-book", "across-book", "within-parasha", "across-parasha")


@dataclass
class Scores:
    values: dict
    tfidf: dict
    idf: dict
    df: dict
    document_count: int


def score_documents(documents, values):
    """Use positive gematria values only; every document counts towards N."""
    documents = [tuple(nodes) for nodes in documents]
    if not documents:
        raise ValueError("No Torah documents selected")
    seen = set()
    tokens = {}
    counts = []
    df = Counter()
    for nodes in documents:
        cnt = Counter()
        for n in nodes:
            if n in seen:
                raise ValueError(f"Node {n} belongs to more than one document")
            seen.add(n)
            g = values.get(n)
            if g is not None and g > 0:
                tokens[n] = g
                cnt[g] += 1
        counts.append(cnt)
        df.update(cnt.keys())
    idf = {g: 1 + log((1 + len(documents)) / (1 + frequency)) for g, frequency in df.items()}
    tfidf = {}
    for nodes, cnt in zip(documents, counts):
        total = sum(cnt.values())
        for n in nodes:
            if n in tokens:
                g = tokens[n]
                tfidf[n] = cnt[g] / total * idf[g]
    return Scores(tokens, tfidf, idf, dict(df), len(documents))


def eligible_groups(scores, cutoff):
    if not isfinite(cutoff) or cutoff < 0:
        raise ValueError("Cutoff must be finite and non-negative")
    buckets = defaultdict(list)
    for n, score in sorted(scores.tfidf.items()):
        if score >= cutoff:
            buckets[scores.values[n]].append(n)
    return buckets


def pair_count(groups, *, spellings=None, contexts=None, scope="all"):
    """Exact combinatorial count, without materializing the potentially huge graph."""
    if scope not in SCOPES or (scope != "all" and contexts is None):
        raise ValueError("Invalid edge scope or missing context mapping")

    def pairs(nodes):
        result = comb(len(nodes), 2)
        if spellings is not None:
            result -= sum(comb(c, 2) for c in Counter(spellings[n] for n in nodes).values())
        return result

    total = 0
    for nodes in groups.values():
        if scope == "all":
            total += pairs(nodes)
            continue
        by_context = defaultdict(list)
        for n in nodes:
            by_context[contexts[n]].append(n)
        within = sum(pairs(ns) for ns in by_context.values())
        total += within if scope.startswith("within-") else pairs(nodes) - within
    return total


def build_edges(scores, groups, *, spellings=None, contexts=None, scope="all"):
    """Materialize both directions; edge weight is the weaker raw endpoint score."""
    edges = defaultdict(dict)
    for nodes in groups.values():
        # Partition before pairing so rejected same-spelling/within-group pairs
        # need not be enumerated in very dense buckets.
        parts = defaultdict(list)
        for n in nodes:
            key = (contexts[n] if scope != "all" else None,
                   spellings[n] if spellings is not None else None)
            parts[key].append(n)

        def link(a, b):
            weight = round(SCALE * min(scores.tfidf[a], scores.tfidf[b]))
            edges[a][b] = weight
            edges[b][a] = weight

        if spellings is None and not scope.startswith("across-"):
            for ns in parts.values():
                for a, b in combinations(ns, 2):
                    link(a, b)
        for ((c1, s1), ns1), ((c2, s2), ns2) in combinations(parts.items(), 2):
            if spellings is not None and s1 == s2:
                continue
            if scope.startswith("within-") and c1 != c2:
                continue
            if scope.startswith("across-") and c1 == c2:
                continue
            for a in ns1:
                for b in ns2:
                    link(a, b)
    return dict(edges)


def collect(api, value_name, representation, reading, document, scope, different_spelling):
    """Select Torah by BHSA book nodes, not by hard-coded slot ranges."""
    F, L = api.F, api.L
    book_nodes = {F.book.v(b): b for b in F.otype.s("book") if F.book.v(b) in TORAH}
    if set(book_nodes) != set(TORAH):
        raise ValueError("All five Torah books must be present in the BHSA source")
    value = api.Fs(value_name).v
    suffix = representation if representation == "lexeme" else f"{representation}_{reading}"
    spelling = api.Fs(f"gem_text_{suffix}").v if different_spelling else None
    start = api.Fs(f"gem_full_start_{reading}").v if representation == "full" else None
    need_parasha = document == "parasha" or scope.endswith("-parasha")
    parasha = api.Fs("parashanum").v if need_parasha else None
    documents, values, spellings, contexts = defaultdict(list), {}, {}, {}
    seen_parashot = set()
    for book in TORAH:
        for verse in L.d(book_nodes[book], otype="verse"):
            p = parasha(verse) if need_parasha else None
            if need_parasha and p not in range(1, 55):
                raise ValueError(f"Missing or invalid BHSaddons parashanum at Torah verse {verse}")
            if need_parasha:
                seen_parashot.add(p)
            doc = verse if document == "verse" else (L.u(verse, otype="chapter")[0] if document == "chapter" else p)
            nodes = documents[doc]  # include empty documents in N
            for n in L.d(verse, otype="word"):
                if start is not None:
                    s = start(n)
                    if s is None:
                        raise ValueError(f"Missing full-form boundary at Torah node {n}")
                    if s != n:
                        continue
                g = value(n)
                if g is None or g <= 0:
                    continue
                nodes.append(n)
                values[n] = g
                if spelling is not None:
                    text = spelling(n)
                    if not text:
                        raise ValueError(f"Missing normalized spelling at Torah node {n}")
                    spellings[n] = text
                if scope != "all":
                    contexts[n] = p if scope.endswith("-parasha") else book
    if need_parasha and seen_parashot != set(range(1, 55)):
        raise ValueError("BHSaddons parashanum must cover all 54 portions")
    return score_documents(documents.values(), values), spellings if different_spelling else None, contexts


def feature_names(method, representation, reading, document):
    suffix = representation if representation == "lexeme" else f"{representation}_{reading}"
    base = f"{method}_{suffix}_torah"
    if document != "verse":
        base += f"_{document}"
    return {kind: f"gem_{kind}_{base}" for kind in ("tfidf", "idf", "df", "match")}


def edge_manifest_path(output):
    return manifest_path(output).with_name("torah-edges.json")


def export(output, names, scores, edges, metadata, summary, inputs):
    from tf.fabric import Fabric

    output = Path(output).resolve()
    provenance = edge_manifest_path(output)
    if provenance.exists() or (output.exists() and any(output.iterdir())):
        raise ValueError("Choose a new/empty output directory and unused provenance path")
    output.mkdir(parents=True, exist_ok=True)
    node_data = {
        names["tfidf"]: {n: round(v * SCALE) for n, v in scores.tfidf.items()},
        names["idf"]: {n: round(scores.idf[g] * SCALE) for n, g in scores.values.items()},
        names["df"]: {n: scores.df[g] for n, g in scores.values.items()},
    }
    desc = {"tfidf": "Gematria TF-IDF, scaled by 1000", "idf": "Torah-wide IDF, scaled by 1000",
            "df": "Number of Torah documents containing gematria value", "match": "Symmetric equal-gematria links weighted by minimum endpoint TF-IDF, scaled by 1000"}
    meta = {name: dict(metadata, valueType="int", description=desc[kind],
                       scoreScale=str(1 if kind == "df" else SCALE)) for kind, name in names.items()}
    meta[names["match"]]["edgeValues"] = True
    writer = Fabric(locations=str(output), silent="deep")
    if not writer.save(nodeFeatures=node_data, edgeFeatures={names["match"]: edges}, metaData=meta,
                       location=str(output), silent="deep"):
        raise RuntimeError("TF-IDF feature export failed")
    for name in names.values():
        path = output / f"{name}.tf"
        lines = path.read_text(encoding="utf-8").splitlines()
        path.write_text("\n".join(line for line in lines if not line.startswith("@dateWritten=")) + "\n", encoding="utf-8", newline="\n")
    check = Fabric(locations=str(output), silent="deep").load(list(names.values()), silent="deep")
    if not check or any(dict(check.Fs(name).items()) != data for name, data in node_data.items()):
        raise RuntimeError("TF-IDF node feature round-trip mismatch")
    if dict(check.Es(names["match"]).items()) != edges:
        raise RuntimeError("TF-IDF edge feature round-trip mismatch")
    manifest = dict(generatorVersion=__version__, generatorSha256=sha256(Path(__file__)),
                    python=platform.python_version(), textFabric=version("text-fabric"),
                    metadata=metadata, inputs=inputs, summary=summary, roundTripVerified=True,
                    features={f"{name}.tf": sha256(output / f"{name}.tf") for name in names.values()})
    provenance.parent.mkdir(parents=True, exist_ok=True)
    provenance.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    return manifest


def main(argv=None):
    from tf.fabric import Fabric

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--gematria", type=Path, default=Path("tf/2021"), help="Existing gematria feature directory")
    parser.add_argument("--output", type=Path, help="New/empty destination; required unless preflight")
    parser.add_argument("--fetch", action="store_true", help="Download pinned BHSA")
    parser.add_argument("--method", choices=METHODS, default="hechrechi")
    parser.add_argument("--representation", choices=("lexeme", "word", "full"), default="full")
    parser.add_argument("--reading", choices=("ketiv", "qere"), default="ketiv")
    parser.add_argument("--document", choices=("verse", "chapter", "parasha"), default="verse")
    parser.add_argument("--cutoff", type=float, default=0.50)
    parser.add_argument("--different-spelling", action="store_true")
    parser.add_argument("--scope", choices=SCOPES, default="all")
    parser.add_argument("--parasha-features", type=Path, help="BHSaddons TF directory with complete parashanum (required for parasha options)")
    parser.add_argument("--max-pairs", type=int, default=1_000_000, help="Safety limit on undirected pairs")
    parser.add_argument("--preflight", action="store_true", help="Count exact edges without writing features")
    args = parser.parse_args(argv)
    try:
        if not args.preflight and args.output is None:
            raise ValueError("--output is required unless --preflight is used")
        if not isfinite(args.cutoff) or args.cutoff < 0 or args.max_pairs < 0:
            raise ValueError("Cutoff and maximum pair count must be non-negative; cutoff must be finite")
        source = fetch_source() if args.fetch else source_directory()
        lock = validate_source(source)
        addon = args.gematria.resolve()
        if args.output is not None and any(args.output.resolve() == p or p in args.output.resolve().parents for p in (source, addon)):
            raise ValueError("Output must be separate from the input feature directories")
        suffix = args.representation if args.representation == "lexeme" else f"{args.representation}_{args.reading}"
        value_name = f"gem_{args.method}_{suffix}_ident"
        dependency = [value_name]
        if args.representation == "full":
            dependency.append(f"gem_full_start_{args.reading}")
        if args.different_spelling:
            dependency.append(f"gem_text_{suffix}")
        paths = [source, addon]
        need_parasha = args.document == "parasha" or args.scope.endswith("-parasha")
        if need_parasha:
            if args.parasha_features is None:
                raise ValueError("Specify --parasha-features for parasha options")
            paths.append(args.parasha_features.resolve())
        inputs = {"bhsa": lock, "gematria": {f"{n}.tf": sha256(addon / f"{n}.tf") for n in dependency}}
        if need_parasha:
            inputs["parashanumSha256"] = sha256(paths[-1] / "parashanum.tf")
        api = Fabric(locations=[str(p) for p in paths], silent="deep").load(
            ["book", "chapter", "verse"] + dependency + (["parashanum"] if need_parasha else []), silent="deep")
        if not api:
            raise RuntimeError("Could not load BHSA and gematria inputs")
        for name in dependency:
            meta = api.Fs(name).meta
            if meta.get("sourceCommit") != lock["commit"] or meta.get("coverage") != "complete-selected-language" or meta.get("languagePolicy") != "all":
                raise ValueError(f"{name} must be a complete all-language feature for the pinned BHSA source")
        scores, spellings, contexts = collect(api, value_name, args.representation, args.reading, args.document, args.scope, args.different_spelling)
        groups = eligible_groups(scores, args.cutoff)
        pairs = pair_count(groups, spellings=spellings, contexts=contexts, scope=args.scope)
        summary = dict(documents=scores.document_count, positiveValueNodes=len(scores.values), distinctValues=len(scores.df),
                       qualifyingNodes=sum(map(len, groups.values())), undirectedPairs=pairs, directedEdges=2 * pairs)
        print(json.dumps(summary, indent=2), flush=True)
        if args.preflight:
            return
        if pairs > args.max_pairs:
            raise ValueError(f"{pairs:,} pairs exceed --max-pairs; raise cutoff or explicitly increase the limit")
        edges = build_edges(scores, groups, spellings=spellings, contexts=contexts, scope=args.scope)
        if sum(map(len, edges.values())) != 2 * pairs:
            raise RuntimeError("Edge count differs from preflight")
        summary["connectedNodes"] = len(edges)
        names = feature_names(args.method, args.representation, args.reading, args.document)
        metadata = dict(author="Tony Jurg", convertedBy="gematria-tf", website="https://github.com/tonyjurg/gematria_TF",
                        coreData="BHSA", version=lock["version"], sourceCommit=lock["commit"],
                        license="CC BY-NC 4.0", licenseUrl="https://creativecommons.org/licenses/by-nc/4.0/",
                        generatorVersion=__version__, nodeType="word", corpus="Torah", documentUnit=args.document,
                        method=args.method, representation=args.representation, reading="lexicon" if args.representation == "lexeme" else args.reading,
                        sourceFeature=value_name, transform="identity", term="positive gematria value",
                        tfFormula="count(value,document)/count(positive-value tokens,document)",
                        idfFormula="1+ln((1+N)/(1+DF))", cutoff=str(args.cutoff), cutoffPolicy="both raw endpoint scores >= cutoff",
                        edgeScope=args.scope, spellingPolicy="different normalized spellings" if args.different_spelling else "include identical spellings",
                        edgeDirection="symmetric, both directions stored; no self loops", rounding="round to nearest integer, ties to even",
                        fullFormPolicy="first slot only" if args.representation == "full" else "not applicable")
        export(args.output, names, scores, edges, metadata, summary, inputs)
        print(f"Verified four feature files in {args.output}")
    except (ValueError, RuntimeError, OSError) as exc:
        parser.exit(1, f"gematria-tf edges: {exc}\n")


if __name__ == "__main__":
    main()
