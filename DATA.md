# Data Availability and Handling

## Raw Data

The full analysis expects Pushshift-style Reddit dumps in newline-delimited JSON format compressed with Zstandard:

```text
data/raw/Drugs_comments.zst
data/raw/Drugs_submissions.zst
```

These raw files are not included in this repository. They are large and may be subject to Reddit, Pushshift, institutional, and downstream redistribution constraints. Researchers should obtain data through appropriate authorized channels and comply with applicable terms and policies.

## Included Sample Data

The repository includes two small CSV files for inspection and smoke testing:

```text
data/sample/first100_comments.csv
data/sample/first100_submissions.csv
```

Each file contains sampled Reddit record identifiers, scores, and text fields. These samples are included only to document the expected record shape and are not sufficient to reproduce full-study results.

## Privacy and Ethics

This project is designed for aggregate analysis of public online discourse. Do not use this code to identify, contact, profile, or target individual Reddit users. Reports and publications should aggregate outputs and avoid quoting sensitive text unless permitted by the relevant research protocol and publication venue.

## Expected Raw Record Fields

The analysis code uses the following fields when available:

- `created_utc`: Unix timestamp for monthly aggregation and first-mention detection.
- `body`: comment text.
- `title`: submission title.
- `selftext`: submission body text; `[deleted]` and `[removed]` values are ignored.
- `score`: Reddit score used in the popularity-vs-favorability visualization.
