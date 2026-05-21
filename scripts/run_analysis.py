# run_analysis.py
import sys
from pathlib import Path
project_root = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(project_root))

import argparse
from pathlib import Path
from collections import defaultdict

import pandas as pd


from src.slang_counter import main as run_count
from src.temporal_aggregation import aggregate_slang_by_month
from src.temporal_viz import (
    compute_relative_share_df,
    plot_relative_share,
    plot_monthly_usage_trends,
    plot_total_frequencies,
    summarize_first_and_peak,
    plot_first_vs_peak,
    compute_monthly_seasonality,
    compute_weekly_seasonality,
    plot_seasonality_dual,
    prepare_monthly_series,
    plot_stl_decomposition_dual,
    plot_popularity_vs_favorability
)

from src.stream_utils import stream_zst_json

def main():
    p = argparse.ArgumentParser(
        description="Run full r/Drugs slang-term temporal analysis"
    )
    p.add_argument(
        "--raw-dir", "-r", type=Path, default=Path("data/raw"),
        help="Directory containing Drugs_comments.zst and Drugs_submissions.zst"
    )
    p.add_argument(
        "--threshold", "-t", type=int, default=100,
        help="Min term frequency to keep in filtered list"
    )
    p.add_argument(
        "--top-n", "-n", type=int, default=5,
        help="Number of top terms for Top-N analyses"
    )
    p.add_argument(
        "--stl-terms", "-s", type=str, nargs='+', default=None,
        help=(
            "Comma-separated list of terms for STL. Accepts spaces for multi-word terms. "
            "Examples: -s fent,china white  or  -s fent "
            "'china white'  or  -s fent -s 'china white'"
        )
    )
    args = p.parse_args()

    # locate files
    comments_zst    = args.raw_dir / "Drugs_comments.zst"
    submissions_zst = args.raw_dir / "Drugs_submissions.zst"
    files = [comments_zst, submissions_zst]

    # 1) Count and filter slang → prints full & filtered, returns filtered_terms
    print("\n=== Counting slang frequencies ===")
    slang_terms = run_count(args.raw_dir, args.threshold)

    # 2) Aggregate by month & record first timestamps
    print("\n=== Aggregating by month ===")
    monthly_counts, first_mentions = aggregate_slang_by_month(files, slang_terms)

    # 3) Relative‐share stacked area
    print("\n=== Plotting relative share ===")
    df_pct = compute_relative_share_df(monthly_counts)
    plot_relative_share(
        df_pct,
        title="Relative Monthly Share of Slang Terms",
        top_n=args.top_n,
        fig_num=1,
        show=False
    )

    # 4) Top‐N vs Others line trends
    print("\n=== Plotting Top-N vs Others ===")
    plot_monthly_usage_trends(
        monthly_counts,
        top_n=args.top_n,
        title=f"Top {args.top_n} Slang vs Others",
        fig_num=2,
        show=False
    )

    # 5) Total frequencies over time
    print("\n=== Plotting total frequencies ===")
    plot_total_frequencies(
        monthly_counts,
        title="Total Slang Mentions Over Time",
        fig_num=3,
        show=False
    )

    # 6) First‐vs‐Peak bar chart
    print("\n=== Plotting first appearance vs peak usage ===")
    summary_df = summarize_first_and_peak(monthly_counts, first_mentions)
    plot_first_vs_peak(summary_df, fig_num=4, show=False)

    # 7) Seasonality
    print("\n=== Plotting seasonality ===")
    top_terms = summary_df.sort_values("PeakCount", ascending=False).head(args.top_n).index.tolist()
    monthly_seas = compute_monthly_seasonality(monthly_counts, top_terms)
    weekly_seas = compute_weekly_seasonality(monthly_counts, top_terms)
    plot_seasonality_dual(monthly_seas, weekly_seas, fig_num=5, show=False)

    # 8) STL decomposition (raw + normalized)
    print("\n=== Plotting STL decomposition ===")
    # build global index
    all_months = [m for counts in monthly_counts.values() for m in counts.keys()]
    all_dates  = pd.to_datetime(all_months)
    start = all_dates.min().to_period("M").to_timestamp()
    end   = all_dates.max().to_period("M").to_timestamp()
    full_index = pd.date_range(start, end, freq="MS")
    # compute totals series for normalization
    totals = sum(prepare_monthly_series(monthly_counts[term], full_index) for term in slang_terms)

    # Decide which terms to decompose: user-provided list or fallback to top terms
    if args.stl_terms:
        # args.stl_terms may be a list of tokens (due to spaces). Join then split by comma.
        raw_terms = ' '.join(args.stl_terms) if isinstance(args.stl_terms, list) else str(args.stl_terms)
        stl_terms = [t.strip().lower() for t in raw_terms.split(',') if t.strip()]
    else:
        stl_terms = [t.lower() for t in top_terms]

    if not stl_terms:
        print("No STL terms provided or derived; skipping STL decomposition.")
    else:
        # Use only the first term to keep figure count at seven
        term = stl_terms[0]
        print(f"-- STL (raw + normalized) for '{term}'")
        s = prepare_monthly_series(monthly_counts.get(term, {}), full_index)
        share = (s / totals) * 100
        plot_stl_decomposition_dual(
            s,
            share.fillna(0),
            title=f"STL for '{term}' (Raw and Normalized)",
            fig_num=6,
            show=False
        )

    # 9) Popularity vs. Favorability scatter
    print("\n=== Plotting popularity vs favorability ===")
    mention_counts  = defaultdict(int)
    score_sums      = defaultdict(int)
    message_counts  = defaultdict(int)

    def process_record(rec):
        # combine body/title/selftext
        txt = rec.get("body","") or ""
        if "title" in rec:
            txt += " " + (rec.get("title") or "")
        if "selftext" in rec:
            st = rec.get("selftext") or ""
            if st.lower() not in ("[deleted]","[removed]"):
                txt += " " + st
        txt = txt.lower()
        score = rec.get("score", 0)
        for t in slang_terms:
            if t.lower() in txt:
                cnt = txt.count(t.lower())
                mention_counts[t] += cnt
                score_sums[t]     += score
                message_counts[t] += 1

    # stream comments & submissions
    for fp in files:
        for rec in stream_zst_json(str(fp)):
            process_record(rec)

    plot_popularity_vs_favorability(
        mention_counts,
        score_sums,
        message_counts,
        title="Popularity vs Favorability",
        fig_num=7,
        show=False
    )

    # Display all figures at once
    import matplotlib.pyplot as plt  # local import to avoid global linter complaints
    plt.show()


if __name__ == "__main__":
    main()
