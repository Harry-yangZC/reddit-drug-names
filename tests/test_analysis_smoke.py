import json
import tempfile
import unittest
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path

import zstandard

from src.slang_counter import count_slang_in_text
from src.stream_utils import stream_zst_json
from src.temporal_aggregation import aggregate_slang_by_month


def write_zst_jsonl(path: Path, records):
    compressor = zstandard.ZstdCompressor()
    payload = "\n".join(json.dumps(record) for record in records).encode("utf-8")
    path.write_bytes(compressor.compress(payload + b"\n"))


class AnalysisSmokeTests(unittest.TestCase):
    def test_stream_zst_json_reads_records(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "records.zst"
            write_zst_jsonl(path, [{"id": "a"}, {"id": "b"}])

            records = list(stream_zst_json(str(path)))

        self.assertEqual(records, [{"id": "a"}, {"id": "b"}])

    def test_count_slang_in_text_matches_single_and_multiword_terms(self):
        cat_counter = Counter()
        term_counter = defaultdict(Counter)

        count_slang_in_text("Fent and china white appeared in the sample.", cat_counter, term_counter)

        category = "Fentanyl and Fentanyl Derivatives"
        self.assertEqual(cat_counter[category], 2)
        self.assertEqual(term_counter[category]["fent"], 1)
        self.assertEqual(term_counter[category]["china white"], 1)

    def test_aggregate_slang_by_month_counts_terms_and_first_mentions(self):
        jan_ts = int(datetime(2024, 1, 15, 12, tzinfo=timezone.utc).timestamp())
        feb_ts = int(datetime(2024, 2, 15, 12, tzinfo=timezone.utc).timestamp())

        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "records.zst"
            write_zst_jsonl(
                path,
                [
                    {"created_utc": jan_ts, "body": "fent fent"},
                    {"created_utc": feb_ts, "title": "china white", "selftext": "[removed]"},
                ],
            )

            monthly_counts, first_mentions = aggregate_slang_by_month(
                [path],
                ["fent", "china white"],
            )

        self.assertEqual(monthly_counts["fent"]["2024-01"], 2)
        self.assertEqual(monthly_counts["china white"]["2024-02"], 1)
        self.assertEqual(first_mentions["fent"], jan_ts)
        self.assertEqual(first_mentions["china white"], feb_ts)

    def test_stl_dual_plot_renders_without_showing(self):
        import matplotlib

        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        import pandas as pd

        from src.temporal_viz import plot_stl_decomposition_dual

        index = pd.date_range("2021-01-01", periods=36, freq="MS")
        raw = pd.Series([(i % 12) + 1 for i in range(36)], index=index, dtype=float)
        normalized = raw / raw.sum() * 100

        plot_stl_decomposition_dual(raw, normalized, "STL smoke test", show=False)

        self.assertGreater(len(plt.get_fignums()), 0)
        plt.close("all")


if __name__ == "__main__":
    unittest.main()
