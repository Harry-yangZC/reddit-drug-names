"""
src/data_inspector.py

Utilities to inspect raw Reddit Pushshift dumps: count records and compute 
time span.
"""
import argparse
import datetime
from typing import List, Optional, Tuple
from pathlib import Path

from stream_utils import stream_zst_json

# ----------------------------------------------------------------------------
# 1) Command-line args to locate raw data
# ----------------------------------------------------------------------------
parser = argparse.ArgumentParser(
    description="Count records and find time span in .zst Reddit dumps"
)
parser.add_argument(
    "--raw-dir", type=str,
    default=str(Path(__file__).resolve().parent.parent / "data" / "raw"),
    help="Path to the raw data directory containing .zst files"
)
args = parser.parse_args()
RAW_DIR = Path(args.raw_dir)


# ----------------------------------------------------------------------------
# 2) Paths to the raw data files
# ----------------------------------------------------------------------------
DRUGS_COMMENTS_PATH = RAW_DIR / "Drugs_comments.zst"
DRUGS_SUBMISSIONS_PATH = RAW_DIR / "Drugs_submissions.zst"


# ----------------------------------------------------------------------------
# 3) Record counting helper
# ----------------------------------------------------------------------------
def count_records(path: Path) -> int:
    """
    Return the total number of JSON records in a .zst file by streaming.
    """
    return sum(1 for _ in stream_zst_json(str(path)))


# ----------------------------------------------------------------------------
# 4) Time‐range extractor
# ----------------------------------------------------------------------------
def get_time_range(file_paths: List[Path]) -> Tuple[Optional[datetime.datetime], 
                                                    Optional[datetime.datetime]]:
    """
    Scan only the `created_utc` field across multiple .zst files,
    returning a tuple (oldest, newest) UTC timestamps as datetime objects.

    If no valid timestamps are found, returns (None, None).
    """
    min_ts = float('inf')
    max_ts = float('-inf')

    for path in file_paths:
        for rec in stream_zst_json(str(path)):
            ts = rec.get('created_utc')
            if ts is None:
                continue
            try:
                ts_val = float(ts)
            except (TypeError, ValueError):
                continue
            if ts_val < min_ts:
                min_ts = ts_val
            if ts_val > max_ts:
                max_ts = ts_val

    if min_ts == float('inf') or max_ts == float('-inf'):
        return None, None

    oldest = datetime.datetime.fromtimestamp(min_ts)
    newest = datetime.datetime.fromtimestamp(max_ts)
    return oldest, newest

# ----------------------------------------------------------------------------
# 5) CLI: run count + time span
# ----------------------------------------------------------------------------
if __name__ == "__main__":
    # 1) Print record counts
    c_comments = count_records(DRUGS_COMMENTS_PATH)
    c_submissions = count_records(DRUGS_SUBMISSIONS_PATH)
    print(f"Total comments records:    {c_comments}")
    print(f"Total submissions records: {c_submissions}")

    # 2) Print time span
    files = [DRUGS_COMMENTS_PATH, DRUGS_SUBMISSIONS_PATH]
    oldest, newest = get_time_range(files)
    if oldest and newest:
        print(f"Oldest record:  {oldest.isoformat()} UTC")
        print(f"Newest record:  {newest.isoformat()} UTC")
    else:
        print("No valid timestamps found in the data files.")
