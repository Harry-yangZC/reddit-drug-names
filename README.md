# Reddit Drug Slang Analysis

This repository contains research code for exploratory analysis of fentanyl-related slang terms in Reddit data from r/Drugs. The workflow streams compressed Pushshift-style Reddit dumps, counts terms from a curated slang lexicon, aggregates mentions over time, and generates temporal visualizations for preliminary academic analysis.

The repository is structured as a reproducible research-code release. Raw Reddit dumps are intentionally excluded because they are large and may be governed by platform, dataset, and institutional access constraints.

## Research Scope

- **Research question:** How do selected fentanyl and fentanyl-derivative slang terms appear and change over time in r/Drugs posts and comments?
- **Lexicon source:** The slang list is derived from the DEA "Drug Slang Code Words" reference, scoped here to the "Fentanyl and Fentanyl Derivatives" category.
- **Primary data type:** Newline-delimited JSON records stored in Zstandard-compressed `.zst` files.
- **Analysis outputs:** Term-frequency summaries, filtered term lists, monthly aggregates, relative-share plots, seasonality plots, STL decompositions, and popularity-vs-favorability scatter plots.

## Repository Structure

```text
.
├── data/
│   └── sample/                 # small Reddit text samples included for inspection only
├── scripts/
│   └── run_analysis.py         # end-to-end analysis entry point
├── src/
│   ├── stream_utils.py         # streaming reader for .zst JSONL dumps
│   ├── slang_mapping.py        # fentanyl-related slang lexicon
│   ├── slang_counter.py        # slang term counting workflow
│   ├── temporal_aggregation.py # monthly aggregation helpers
│   └── temporal_viz.py         # visualization utilities
├── tests/                      # smoke tests that do not require raw Reddit dumps
├── DATA.md                     # data availability and handling notes
├── CITATION.cff                # citation metadata
└── requirements.txt            # portable Python dependencies
```

## Data

The full analysis expects two raw files under `data/raw/`:

```text
data/raw/Drugs_comments.zst
data/raw/Drugs_submissions.zst
```

These files are not committed. See [DATA.md](DATA.md) for details on data access, sample files, and privacy/ethics considerations.

The included files under `data/sample/` contain the first 100 sampled comments and submissions used for lightweight inspection. They are not sufficient to reproduce the full analysis.

## Installation

Use Python 3.10 or newer.

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## Usage

Run the complete workflow after placing the raw `.zst` files in `data/raw/`:

```bash
python -m scripts.run_analysis --raw-dir data/raw --threshold 100 --top-n 5 --stl-terms fent "china white"
```

CLI options:

- `--raw-dir`, `-r`: directory containing `Drugs_comments.zst` and `Drugs_submissions.zst` (default: `data/raw`)
- `--threshold`, `-t`: minimum count required to include a slang term in the filtered list (default: `100`)
- `--top-n`, `-n`: number of top terms used in Top-N visualizations (default: `5`)
- `--stl-terms`, `-s`: one or more terms used for STL decomposition; comma-separated input is also accepted

The counting step writes `filtered_terms.txt` in the current working directory and prints full and thresholded term counts to standard output. The plotting workflow opens Matplotlib figures for inspection.

## Methods Summary

1. Stream comments and submissions from compressed Reddit dumps without loading the full files into memory.
2. Normalize text by lowercasing and tokenizing on non-alphanumeric characters.
3. Match single-word terms and multi-word phrases from the fentanyl-related slang lexicon.
4. Count mentions across comments, submission titles, and submission self-text.
5. Aggregate filtered slang terms by month using each record's `created_utc` timestamp.
6. Generate temporal visualizations, including relative share, raw monthly usage, first appearance vs peak usage, seasonality, STL decomposition, and popularity vs favorability.

## Reproducibility Checks

Run the smoke tests without raw Reddit dumps:

```bash
PYTHONDONTWRITEBYTECODE=1 python -m py_compile src/*.py scripts/run_analysis.py
PYTHONDONTWRITEBYTECODE=1 python -m scripts.run_analysis --help
PYTHONDONTWRITEBYTECODE=1 python -m unittest discover
```

## Limitations

- Slang terms can be ambiguous in natural language; counts are term mentions, not validated drug-use disclosures.
- Reddit data are not representative of the general population.
- Deleted or removed self-text is excluded when recognized as `[deleted]` or `[removed]`.
- The current lexicon is scoped to fentanyl-related terms and is not a comprehensive drug-slang ontology.
- Monthly aggregation uses local timestamp conversion through Python's standard datetime behavior.

## Ethics and Privacy

This repository is intended for aggregate research analysis. Avoid redistributing full Reddit dumps or attempting to identify individual users. When publishing results, report aggregate statistics and follow Reddit, dataset-provider, institutional review, and journal policies.

## Citation

If you use this repository, cite it using the metadata in [CITATION.cff](CITATION.cff).

## License

This code is released under the MIT License. See [LICENSE](LICENSE).
