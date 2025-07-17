"""
src/temporal_aggregation.py

Utilities to aggregate slang-term mentions by month and record first appearance timestamps
from Reddit Pushshift dumps (.zst).
"""
import re
from datetime import datetime
from pathlib import Path
from collections import defaultdict
from typing import List, Dict, Tuple, Optional

from src.stream_utils import stream_zst_json


def aggregate_slang_by_month(
    file_paths: List[Path],
    slang_terms: List[str]
) -> Tuple[Dict[str, Dict[str, int]], Dict[str, Optional[int]]]:
    """
    Scan .zst Reddit dumps and compute:
      - monthly_counts: mapping each slang term -> { 'YYYY-MM': count }
      - first_mention_ts: mapping each slang term -> earliest Unix timestamp seen

    Parameters
    ----------
    file_paths : List[Path]
        Paths to comment/submission .zst files.
    slang_terms : List[str]
        Slang terms to match (case-insensitive).

    Returns
    -------
    monthly_counts : Dict[str, Dict[str, int]]
        Counts per term per month (YYYY-MM).
    first_mention_ts : Dict[str, Optional[int]]
        Earliest timestamp each term was seen, or None if never seen.
    """
    # normalize terms to lowercase
    terms = [t.lower() for t in slang_terms]
    monthly_counts: Dict[str, Dict[str, int]] = {t: defaultdict(int) for t in terms}
    first_mention_ts: Dict[str, Optional[int]] = {t: None for t in terms}

    for fp in file_paths:
        for rec in stream_zst_json(str(fp)):
            ts = rec.get('created_utc')
            if ts is None:
                continue
            try:
                ts_val = int(float(ts))
            except (TypeError, ValueError):
                continue
            # build monthly key
            dt = datetime.fromtimestamp(ts_val)
            month_key = dt.strftime("%Y-%m")

            # collect text fields
            parts: List[str] = []
            body = rec.get('body')
            if isinstance(body, str):
                parts.append(body)
            title = rec.get('title')
            if isinstance(title, str):
                parts.append(title)
            selftext = rec.get('selftext')
            if isinstance(selftext, str) and selftext.lower() not in ('[deleted]', '[removed]'):
                parts.append(selftext)
            if not parts:
                continue
            text = ' '.join(parts).lower()

            # count occurrences of each term
            for term in terms:
                if term in text:
                    if ' ' in term:
                        cnt = text.count(term)
                    else:
                        tokens = re.split(r'[^0-9a-z]+', text)
                        cnt = sum(1 for w in tokens if w == term)
                    if cnt:
                        monthly_counts[term][month_key] += cnt
                        prev = first_mention_ts[term]
                        if prev is None or ts_val < prev:
                            first_mention_ts[term] = ts_val

    return monthly_counts, first_mention_ts
