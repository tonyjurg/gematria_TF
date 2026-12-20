# gematria_TF

[![Project Status: WIP – Initial development is in progress, but there has not yet been a stable, usable release suitable for the public.](https://www.repostatus.org/badges/latest/wip.svg)](https://www.repostatus.org/#wip) [![Tests](https://github.com/tonyjurg/gematria_TF/actions/workflows/tests.yml/badge.svg)](https://github.com/tonyjurg/gematria_TF/actions/workflows/tests.yml)
[![Python](https://img.shields.io/badge/Python-3.11%2B-blue)](https://www.python.org/) ![Jupyter](https://img.shields.io/badge/Jupyter-F37626?logo=jupyter&logoColor=white)
[![Code: MIT](https://img.shields.io/badge/Code-MIT-blue)](LICENSE)
[![Data: CC BY-NC 4.0](https://img.shields.io/badge/Data-CC_BY--NC_4.0-lightgrey)](LICENSE-DATA.md) 
[![Ask DeepWiki](https://img.shields.io/badge/Ask-DeepWiki-blue)](https://deepwiki.com/tonyjurg/gematria_TF)

Gematria assigns numerical values to Hebrew letters and adds them to give a word's value. This project makes those calculations available as [Text-Fabric](https://annotation.github.io/text-fabric/tf/) features for the [ETCBC BHSA](https://etcbc.github.io/bhsa/) Hebrew Bible. You can compare values while keeping each result connected to its word, verse, and linguistic annotations.

For example, the standard value of `שלום` is **376**. With extended final-letter values (Mispar Gadol), it is **936**. Both are included, with names that tell you which convention was used.

The generated dataset is ready to use in [`tf/2021`](tf/2021). It covers **426,590 word slots**, including Hebrew and Aramaic, and contains **25 numerical features, 11 supporting features, three Torah-wide TF-IDF node features and one weighted edge feature**. It extends BHSA 2021 and must be loaded alongside the matching BHSA source. The exact source commit and checksums are recorded in [`provenance/2021/manifest.json`](provenance/2021/manifest.json) and [`provenance/2021/torah-edges.json`](provenance/2021/torah-edges.json).

## Torah-wide gematria connections

The weighted edge feature `gem_match_hechrechi_full_ketiv_torah` connects reconstructed written words of equal standard gematria value when both verse-level TF-IDF scores reach 0.50. IDF uses all five Torah books together (5,853 verses). There are **267,485 unique pairs** (534,970 directed edges, because both directions are stored). Node scores and edge weights are integers scaled by 1,000. See the [TF-IDF and edge guide](docs/torah-edges.md) for formulas, querying, configurable cutoffs and other methods.



## What is `gematria_tf`?

`gematria_tf` is the Python library defined in this repository's [`gematria_tf/`](gematria_tf/) directory. It contains the calculation and generation code used by the notebooks and command-line tool. The names refer to three related parts of the project:

| Name | Meaning |
|---|---|
| `gematria_TF` | The repository and project as a whole |
| `gematria_tf` | The local Python package: letter values, normalization, BHSA text representations, and feature export |
| `tf/2021/` | The generated `.tf` dataset that you load with Text-Fabric |

For example, this import uses the function exported by [`gematria_tf/__init__.py`](gematria_tf/__init__.py) and implemented in [`calculator.py`](gematria_tf/calculator.py):

```python
from gematria_tf import calculate

print(calculate("שלום"))  # 376
```

Run this from the repository root with its Python environment selected. Python finds the local `gematria_tf` directory there. Installing `requirements-notebooks.txt` installs the external dependencies; the library's own source comes with the repository and has no separate installation step. If an import reports `ModuleNotFoundError: No module named 'gematria_tf'`, check that your notebook's working directory is the repository root.

[Text-Fabric](https://annotation.github.io/text-fabric/tf/) is the external library imported as `tf`. It loads and writes the feature files. The `calculate()` function can work directly on a Hebrew string without loading Text-Fabric or BHSA. To use the already-generated dataset, load `tf/2021/` alongside BHSA through Text-Fabric; no `gematria_tf` import is needed.
## Application using this dataset

<a href="https://tonyjurg.github.io/parasha-gematria-browser/"><img src="docs/assets/parasha-gematria-browser.svg" alt="Parasha Gematria Browser logo" width="112" height="112"></a>

[**Parasha Gematria Browser**](https://github.com/tonyjurg/parasha-gematria-browser) is an application built on this Text-Fabric dataset. It provides an interactive reader for all 54 Torah portions: choose a gematria method, text representation, and ketiv or qere reading, then select a word to find matching verses, sentences, clauses, or phrases within the chosen portion. You can also find passages containing two or more words with the same value.

Its exporter reads the numerical features and full-word boundaries from `gematria_TF`, combines them with BHSA text and linguistic annotations and BHSaddons portion information, and produces static files for the browser. The application uses the dataset's calculated values; readers can explore them online without installing Python or Text-Fabric.

[Open the browser](https://tonyjurg.github.io/parasha-gematria-browser/) · [Source code and documentation](https://github.com/tonyjurg/parasha-gematria-browser) · [Browser guide](https://tonyjurg.github.io/parasha-gematria-browser/info.html)

## Where to start

- **Use the values in your own research:** follow [Getting started](docs/getting-started.md) to download and load the dataset.
- **See a worked analysis:** open the [Genesis 1 notebook](genesis1_duplicate_gematria.ipynb) to find words with equal values and inspect their verses.
- **Understand the calculations:** read [Methods and conventions](docs/methods.md) and the [text representation guide](docs/representations.md).
- **Explore research use cases:** the [use-case notebooks](docs/examples.md) test equal-value patterns in names, nouns, verbs and objects, construct chains, and adjectives against shuffled baselines.
- **Reproduce or extend the data:** use the [generation notebook](create_gematria_features.ipynb) or the [command-line instructions](docs/generate.md).

The [documentation overview](docs/index.md) brings these guides together. The [feature catalogue](docs/features.md) lists all published features and their coverage.

## Run the notebooks

Use Python **3.11 or newer**. From the repository root, create an environment:

```console
python -m venv .venv
```

Activate it in Windows PowerShell:

```powershell
.venv\Scripts\Activate.ps1
```

On Linux or macOS, use `source .venv/bin/activate`. Then install the notebook dependencies and open Jupyter:

```console
python -m pip install -r requirements-notebooks.txt
python -m jupyter lab
```

Select the environment's Python kernel and run each notebook from top to bottom. The first run needs network access to obtain the pinned BHSA data; subsequent runs reuse Text-Fabric's standard copy.

| Notebook | What you will learn |
|---|---|
| [Create the features](create_gematria_features.ipynb) | Inspect BHSA's word divisions, compare the five methods, export a 100-slot sample, and reload it to check the values. Each run uses a new output directory. |
| [Duplicate values in Genesis 1](genesis1_duplicate_gematria.ipynb) | Load the published features and compare full written forms under Hechrechi and Gadol. The table includes repeated spellings; a switch restricts it to different spellings with equal values. |

The Genesis example uses published features without importing this project's Python modules. The generation notebook uses the local `gematria_tf` library, so run it from the repository root. Saved outputs in the Genesis example let you read its results before running it yourself.

## What is being counted?

BHSA word slots do not always correspond to complete written words. In Genesis 1:1, for example, `בראשית` is divided into `ב` and `ראשית`. Their standard values are **2** and **911**; the reconstructed full form has value **913**.

| Representation | Input to the calculation |
|---|---|
| `lexeme` | The normalized dictionary form in BHSA's `lex_utf8` annotation |
| `word` | The consonants of an individual BHSA word slot |
| `full` | Consecutive slots joined across empty trailers within a verse; any non-empty trailer (space, maqaf, sof pasuq) ends the group |

Full-form values repeat on every constituent slot. When counting or summing full forms, keep only slots whose own node ID equals their start value, `F.gem_full_start_ketiv.v(node) == node` (or the corresponding qere feature). Otherwise an attached prefix can make you count the same form twice. Suffix letters already present in the source are included; no suffix is appended separately.

**Ketiv** is the written form. **Qere** uses BHSA's explicitly recorded reading where one exists and otherwise uses the written form. Explicit empty readings remain empty. Lexeme features are shared between readings. The published dataset uses the identity transformation; Atbash and Albam can be generated separately.

A name such as `gem_hechrechi_full_ketiv_ident` therefore tells you the method, representation, reading, and transformation. Supporting features retain the normalized input text, group boundaries, and qere status so you can inspect how a value was obtained.

One qere in the pinned source, **Psalm 72:17, node 322495**, contains the literal digits `97`. Its qere word and full-form values are omitted and flagged in `gem_qere_error`; ketiv remains available. An absent value means unavailable, not zero.

## Numerical methods

Method | Definition | Final letters | `שלום`
---|---|---|---:
`hechrechi` | Sum conventional values 1–9, 10–90, 100–400 | Same as base forms | 376
`gadol` | Conventional sum with extended final values | ך=500 ם=600 ן=700 ף=800 ץ=900 | 936
`sidduri` | Sum alphabet positions 1–22 | Same as base forms | 52
`katan` | Sum each conventional letter value reduced to one digit | Same as base forms | 16
`katan_mispari` | Digital root of the **Hechrechi total** | Same as base forms | 7

Katan does not reduce the final sum again. Katan Mispari does; the empty string has
value zero. The named variants are operational definitions, not a claim that every
historical author used identical conventions. The numerical baseline and variant
distinctions follow the [Encyclopaedia Judaica “Gematria” entry, hosted by Jewish
Virtual Library](https://jewishvirtuallibrary.org/jsource/judaica/ejud_0002_0007_0_07165.html).

Atbash and Albam are independent **letter transformations**, applied before any
weighting. Atbash reverses the 22-letter alphabet; Albam swaps its two 11-letter
halves. Both fold input finals to base forms and emit base forms without inventing
new positional finals. Consequently Gadol and Hechrechi agree after these
transformations. Identity preserves the source's final letters.

```python
from gematria_tf import calculate
assert calculate("בְּרֵאשִׁ֖ית") == 913
assert calculate("שלום", method="gadol") == 936
assert calculate("בבל", transform="atbash") == 620
```

## Reproduce the features

The notebooks and CLI use the same library. From the repository root, generate a small sample with both readings:

```console
python -m gematria_tf.cli --fetch --limit 100 --readings ketiv qere --output output/sample/2021
```

For the complete dataset, omit `--limit` and choose a fresh destination:

```console
python -m gematria_tf.cli --fetch --readings ketiv qere --output output/reproduced/2021
```

Both the output directory and its external provenance manifest must be unused. The committed `tf/2021` directory already contains the published dataset, so always pass a fresh `--output`: the default (`tf/2021`) is refused. Without `--readings`, only ketiv is generated. A run targeting `output/sample/2021` puts its manifest at `output/sample/provenance/2021/manifest.json`.

BHSA is downloaded through Text-Fabric into its standard data tree, normally `~/text-fabric-data/github/etcbc/bhsa/tf/2021`. Required source files are checked against the pinned hashes before calculation. The exporter then reloads each generated feature and compares every node/value pair with the calculated result. See [Regenerate or extend](docs/generate.md) for transformations, language filtering, and other options.

## Working on the project

Install the development dependencies and run the tests:

```console
python -m pip install -r requirements-dev.txt
python -m pytest -q
```

To check the committed dataset against BHSA and the worked examples, run `python scripts/verify_dataset.py` after obtaining the matching source. The [validation guide](docs/validation.md) explains the checks; [Building and publishing](docs/publishing.md) describes the documentation build.

| Location | Contents |
|---|---|
| `gematria_tf/` | Calculator, Unicode normalization, BHSA adapter, grouping rules, exporter, CLI, Torah edge generator, and source lock |
| `tf/2021/` | Published add-on features; BHSA's core features are loaded separately |
| `provenance/2021/` | Source and output hashes, generation settings, and software versions |
| `docs/` | User guides, technical reference, and source audit |
| `scripts/` | Dataset verification, source auditing, and documentation build |
| `tests/` | Numerical examples, normalization, grouping, export/reload, and notebook checks |
| `output/` | Ignored local samples and generated artifacts |

## AI assistance disclosure

This project was created with assistance from OpenAI Codex. The human
maintainer remains responsible for reviewing, testing, and accepting all code
and documentation changes.

## Sources, licenses, and citation

Method definitions and their historical context are discussed in [Sources and citation](docs/sources.md). Numerical equality is a result of the selected conventions; it does not by itself establish an author's intent.

The notebook workflow draws on Tony Jurg's [TF-IDF feature project](https://github.com/tonyjurg/Create_TF-IDF_Text-Fabric_features). Attribution and implementation references are recorded in [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).

Python code is [MIT licensed](LICENSE); documentation and notebook prose follow [CC BY 4.0](LICENSE-DOCS.md). BHSA-derived data and audit excerpts follow the source's [CC BY-NC 4.0 terms](LICENSE-DATA.md).

When using the dataset, cite [this software](CITATION.cff), [BHSA](https://doi.org/10.17026/dans-z6y-skyh), and the exact source commit in the provenance manifest.
