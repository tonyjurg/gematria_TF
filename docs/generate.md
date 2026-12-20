# Regenerate or extend

You do not need to generate anything to use the committed dataset. These instructions are for researchers who want to reproduce it or select different methods, readings, or transformations.

## Reproduce the committed combinations

From the repository root, after [setting up Python](getting-started.md):

```console
python -m gematria_tf.cli --fetch --readings ketiv qere --output output/reproduced/2021
```

This writes the five methods for lexeme, word, and full representations, with identity transformation and both readings. It creates the **36 base feature files** and a provenance manifest. It does not overwrite the dataset in `tf/2021`.

Generate the four additional Torah-wide TF-IDF and edge features separately, using the existing gematria inputs:

```console
python -m gematria_tf.torah_edges --output output/torah-edges/2021
```

See [Torah-wide TF-IDF and matching edges](torah-edges.md) for preflight, cutoff, method, representation, document unit, and spelling/scope filters.

Use an **empty output directory** for each run. The generator refuses to mix results from different policies in an existing directory.

## Try a small sample first

```console
python -m gematria_tf.cli --fetch --limit 100 --readings ketiv qere --output output/sample/2021
```

`--limit 100` selects the first 100 word slots and labels the output as partial. Full forms are still reconstructed from the complete source, so a group is not cut off at the sample boundary.

## Add Atbash and Albam

```console
python -m gematria_tf.cli --fetch --readings ketiv qere --transforms identity atbash albam --output output/extended/2021
```

This produces **75 numerical features** plus the 11 supporting features. Transformation names appear in the feature names (`ident` for `identity`; `atbash` and `albam` unchanged), so their values remain distinct from the identity results.

## Other choices

Option | Effect
---|---
`--methods hechrechi gadol` | Generate only the named numerical methods
`--readings ketiv` | Use the written text; lexeme features remain included
`--language hebrew` | Omit Aramaic slots from output
`--output DIR` | Destination for the `.tf` files. Must be new or empty. The default, `tf/2021`, already holds the published dataset and is refused, so always set this
`--readings ketiv qere` | Choose readings. Default: `ketiv` only, so pass both to match the published dataset
`--transforms identity atbash albam` | Choose letter transformations. Default: `identity` only
`--limit N` | Use only the first N selected word slots; output is labelled partial
`--fetch` | Obtain BHSA through Text-Fabric in its standard data directory
`--help` | Show all options

Groups are reconstructed before language filtering. Start/end features refer to the original BHSA node IDs, including neighbours outside a filtered or limited output.

## Check the result

The generator reloads each `.tf` file through Text-Fabric and compares every emitted node/value pair to the calculated values. The external provenance manifest records the exact source and feature checksums, settings, software versions, and unavailable readings.

To verify the **committed** dataset and its worked examples:

```console
python scripts/verify_dataset.py
```

To run the local tests:

```console
python -m pip install -r requirements-dev.txt
python -m pytest -q
```

See [validation results](validation.md) and the [production notebook](../create_gematria_features.ipynb) for more detail.

## Keep TF feature directories clean

Only `.tf` feature files are written to the selected output directory. The committed manifest is [provenance/2021/manifest.json](../provenance/2021/manifest.json). A generation to `output/sample/2021` writes its manifest to `output/sample/provenance/2021/manifest.json`. Both the output directory and its corresponding manifest must be unused for a fresh generation.
