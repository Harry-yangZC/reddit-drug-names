#!/usr/bin/env python3
"""
src/temporal_viz.py

Comprehensive temporal-visualization utilities for Reddit slang analysis:
1. Relative-share area charts
2. Top-N vs Others line plots
3. Total-frequency time series
4. First-appearance vs peak-usage bar charts
5. Monthly and weekly seasonality bar charts
6. STL decomposition plots (raw and normalized)
7. Popularity vs Favorability Scatter 
"""
import re
from typing import Dict, List, Tuple, Optional
from datetime import datetime
from collections import defaultdict

import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import matplotlib.dates as mdates
from statsmodels.tsa.seasonal import STL

# ----------------------------------------------------------------------------
# 1) Relative Share Over Time
# ----------------------------------------------------------------------------
def compute_relative_share_df(
    monthly_counts: Dict[str, Dict[str, int]]
) -> pd.DataFrame:
    """
    From monthly_counts[term]["YYYY-MM"] → count,
    return DataFrame indexed by Timestamp (YYYY-MM-01) with each column's
    percentage share per month.
    """
    df = pd.DataFrame.from_dict(monthly_counts).fillna(0).astype(int)
    df.index = pd.to_datetime(df.index.astype(str) + "-01", format="%Y-%m-%d")
    df = df.sort_index()
    totals = df.sum(axis=1)
    with np.errstate(divide='ignore', invalid='ignore'):
        df_pct = df.div(totals, axis=0).mul(100).fillna(0)
    return df_pct


def plot_relative_share(
    df_pct: pd.DataFrame,
    title: str = "Relative Monthly Share (%)",
    top_n: Optional[int] = None,
    fig_num: Optional[int] = None,
    show: bool = True
) -> None:
    """
    Stacked-area plot of relative share. If top_n is set, plot only top_n terms
    by total share + an 'Other' series.
    """
    df_plot = df_pct.copy()
    if top_n and top_n < df_plot.shape[1]:
        top_terms = df_plot.sum().nlargest(top_n).index.tolist()
        other = df_plot.drop(columns=top_terms).sum(axis=1)
        other.name = 'Other'
        df_plot = df_plot[top_terms].join(other)
    fig, ax = plt.subplots(figsize=(10, 6), num=fig_num)
    ax.stackplot(
        df_plot.index,
        [df_plot[col] for col in df_plot.columns],
        labels=df_plot.columns,
        alpha=0.8
    )
    ax.set_title(title, fontsize=14)
    ax.set_xlabel("Date")
    ax.set_ylabel("Share of Slang Mentions (%)")
    ax.set_ylim(0, 100)
    ax.xaxis.set_major_locator(mdates.YearLocator())
    ax.xaxis.set_major_formatter(mdates.DateFormatter('%Y'))
    plt.xticks(rotation=45)
    ax.legend(loc='lower right', ncol=2, fontsize=8)
    plt.tight_layout()
    if show:
        plt.show()

# ----------------------------------------------------------------------------
# 2) Top-N vs Others Usage Trends
# ----------------------------------------------------------------------------
def plot_monthly_usage_trends(
    monthly_counts: Dict[str, Dict[str, int]],
    top_n: int = 5,
    title: str = "Monthly Usage: Top-N vs Others",
    fig_num: Optional[int] = None,
    show: bool = True
) -> None:
    """
    Line plot comparing top_n terms by raw count vs aggregated 'Others'.
    """
    df = pd.DataFrame.from_dict(monthly_counts).fillna(0).astype(int)
    df.index = pd.to_datetime(df.index.astype(str) + "-01", format="%Y-%m-%d")
    df = df.sort_index()
    top_terms = df.sum().nlargest(top_n).index.tolist()
    others = df.drop(columns=top_terms).sum(axis=1)
    others.name = 'Others'
    df_plot = pd.concat([df[top_terms], others], axis=1)
    fig, ax = plt.subplots(figsize=(12, 6), num=fig_num)
    for col in df_plot.columns:
        lw = 2 if col in top_terms else 1.5
        alpha = 1.0 if col in top_terms else 0.6
        ax.plot(df_plot.index, df_plot[col], label=col, linewidth=lw, alpha=alpha)
    ax.set_title(title, fontsize=14)
    ax.set_xlabel("Date")
    ax.set_ylabel("Mentions per Month")
    ax.xaxis.set_major_locator(mdates.YearLocator())
    ax.xaxis.set_major_formatter(mdates.DateFormatter('%Y'))
    plt.xticks(rotation=45)
    plt.grid(alpha=0.3)
    ax.legend(loc='upper left', bbox_to_anchor=(1.02, 1.0))
    plt.tight_layout(rect=(0,0,0.85,1))
    if show:
        plt.show()

# ----------------------------------------------------------------------------
# 3) Total Frequencies Over Time
# ----------------------------------------------------------------------------
def plot_total_frequencies(
    monthly_counts: Dict[str, Dict[str, int]],
    title: str = "Total Frequencies Over Time",
    fig_num: Optional[int] = None,
    show: bool = True
) -> None:
    """
    Plot total monthly mentions across all terms.
    """
    df = pd.DataFrame.from_dict(monthly_counts).fillna(0).astype(int)
    df.index = pd.to_datetime(df.index.astype(str) + "-01", format="%Y-%m-%d")
    df = df.sort_index()
    total = df.sum(axis=1)
    fig, ax = plt.subplots(figsize=(10,5), num=fig_num)
    ax.plot(total.index, total.values, marker='o', linewidth=2)
    ax.set_title(title, fontsize=14)
    ax.set_xlabel("Date")
    ax.set_ylabel("Total Mentions")
    ax.xaxis.set_major_locator(mdates.YearLocator())
    ax.xaxis.set_major_formatter(mdates.DateFormatter('%Y'))
    plt.xticks(rotation=45)
    plt.grid(alpha=0.3)
    plt.tight_layout()
    if show:
        plt.show()

# ----------------------------------------------------------------------------
# 4) First Appearance vs Peak Usage
# ----------------------------------------------------------------------------
def summarize_first_and_peak(
    monthly_counts: Dict[str, Dict[str, int]],
    first_mention_ts: Dict[str, Optional[int]]
) -> pd.DataFrame:
    """
    Returns DataFrame with columns [FirstAppearance (YYYY-MM-DD), PeakYear, PeakCount].
    """
    year_cnt = {term: defaultdict(int) for term in monthly_counts}
    for term, mcounts in monthly_counts.items():
        for mon, cnt in mcounts.items():
            year = int(mon.split('-')[0])
            year_cnt[term][year] += cnt
    rows = []
    for term, yc in year_cnt.items():
        if not yc:
            continue
        peak_year, peak_cnt = max(yc.items(), key=lambda x: x[1])
        ts = first_mention_ts.get(term)
        first_dt = datetime.fromtimestamp(ts).strftime("%Y-%m-%d") if ts else 'N/A'
        rows.append({'Term': term,
                     'FirstAppearance': first_dt,
                     'PeakYear': peak_year,
                     'PeakCount': peak_cnt})
    df = pd.DataFrame(rows).set_index('Term')
    return df


def plot_first_vs_peak(
    summary_df: pd.DataFrame,
    start_year: int = 2005,
    title: str = "First Appearance vs Peak Usage",
    fig_num: Optional[int] = None,
    show: bool = True
) -> None:
    """
    Grouped bar chart: first vs peak year per term.
    """
    terms = summary_df.index.tolist()
    first_years = [int(x.split('-')[0]) if x!='N/A' else None for x in summary_df['FirstAppearance']]
    peak_years = summary_df['PeakYear'].astype(int).tolist()
    x = np.arange(len(terms))
    w=0.35
    fig, ax = plt.subplots(figsize=(10,5), num=fig_num)
    ax.bar(x-w/2, first_years, w, label='First', color='skyblue')
    ax.bar(x+w/2, peak_years, w, label='Peak', color='salmon')
    ax.set_xticks(x)
    ax.set_xticklabels(terms, rotation=45, ha='right')
    ax.set_ylabel('Year')
    ax.set_title(title, fontsize=14)
    ax.legend()
    max_y = max([y for y in peak_years if y])+1
    ax.set_ylim(start_year, max_y)
    for i in range(len(terms)):
        if first_years[i] is not None:
            ax.text(i-w/2, first_years[i]+0.2, str(first_years[i]), ha='center', va='bottom', fontsize=8)
        ax.text(i+w/2, peak_years[i]+0.2, str(peak_years[i]), ha='center', va='bottom', fontsize=8)
    plt.tight_layout()
    if show:
        plt.show()

# ----------------------------------------------------------------------------
# 5) Seasonality: Monthly & Weekly
# ----------------------------------------------------------------------------
def compute_monthly_seasonality(
    monthly_counts: Dict[str, Dict[str, int]],
    top_terms: List[str]
) -> pd.DataFrame:
    """
    Returns avg relative share per calendar month for the specified top_terms.
    """
    df = pd.DataFrame.from_dict(monthly_counts).fillna(0).astype(int)
    df.index = pd.to_datetime(df.index.astype(str) + "-01")
    df = df.sort_index()
    df_top = df[top_terms]
    rel = df_top.div(df_top.sum(axis=1), axis=0).mul(100)
    rel['month'] = rel.index.month
    return rel.groupby('month')[top_terms].mean()


def plot_monthly_seasonality(
    monthly_seasonality: pd.DataFrame,
    title: str = "Monthly Seasonality",
    fig_num: Optional[int] = None,
    show: bool = True
) -> None:
    """
    Stacked bar of monthly seasonal averages (Jan–Dec).
    """
    fig, ax = plt.subplots(figsize=(10,6), num=fig_num)
    monthly_seasonality.plot(
        kind='bar', stacked=True,
        colormap='tab20', ax=ax
    )
    ax.set_xticklabels(['Jan','Feb','Mar','Apr','May','Jun','Jul','Aug','Sep','Oct','Nov','Dec'], rotation=45)
    ax.set_ylabel('Avg Share (%)')
    ax.set_title(title, fontsize=14)
    ax.legend(title='Term', bbox_to_anchor=(1.05,1), loc='upper left')
    plt.tight_layout()
    if show:
        plt.show()


def compute_weekly_seasonality(
    monthly_counts: Dict[str, Dict[str, int]],
    top_terms: List[str]
) -> pd.DataFrame:
    """
    Upsample monthly → daily, forward-fill, then compute avg relative share per weekday (Mon=0…Sun=6).
    """
    df = pd.DataFrame.from_dict(monthly_counts).fillna(0).astype(int)
    df.index = pd.to_datetime(df.index.astype(str) + "-01")
    df_top = df[top_terms]
    daily = df_top.resample('D').ffill()
    rel = daily.div(daily.sum(axis=1), axis=0).mul(100)
    rel['weekday'] = rel.index.dayofweek
    return rel.groupby('weekday')[top_terms].mean()


def plot_weekly_seasonality(
    weekly_seasonality: pd.DataFrame,
    title: str = "Weekly Seasonality",
    fig_num: Optional[int] = None,
    show: bool = True
) -> None:
    """
    Stacked bar of weekly seasonal averages (Mon–Sun).
    """
    fig, ax = plt.subplots(figsize=(10,6), num=fig_num)
    weekly_seasonality.plot(
        kind='bar', stacked=True,
        colormap='tab20', ax=ax
    )
    ax.set_xticklabels(['Mon','Tue','Wed','Thu','Fri','Sat','Sun'], rotation=45)
    ax.set_ylabel('Avg Share (%)')
    ax.set_title(title, fontsize=14)
    ax.legend(title='Term', bbox_to_anchor=(1.05,1), loc='upper left')
    plt.tight_layout()
    if show:
        plt.show()


def plot_seasonality_dual(
    monthly_seasonality: pd.DataFrame,
    weekly_seasonality: pd.DataFrame,
    title: str = "Seasonality (Monthly & Weekly)",
    fig_num: Optional[int] = None,
    show: bool = True
) -> None:
    """
    Render monthly and weekly seasonality as two stacked bar charts side-by-side
    within a single figure to represent the "seasonality" visualization type.
    """
    fig, axes = plt.subplots(1, 2, figsize=(14, 6), num=fig_num)
    # Monthly
    monthly_seasonality.plot(
        kind='bar', stacked=True, colormap='tab20', ax=axes[0]
    )
    axes[0].set_xticklabels(
        ['Jan','Feb','Mar','Apr','May','Jun','Jul','Aug','Sep','Oct','Nov','Dec'], rotation=45
    )
    axes[0].set_ylabel('Avg Share (%)')
    axes[0].set_title('Monthly')
    axes[0].legend(title='Term', bbox_to_anchor=(1.05,1), loc='upper left')
    # Weekly
    weekly_seasonality.plot(
        kind='bar', stacked=True, colormap='tab20', ax=axes[1]
    )
    axes[1].set_xticklabels(['Mon','Tue','Wed','Thu','Fri','Sat','Sun'], rotation=45)
    axes[1].set_ylabel('Avg Share (%)')
    axes[1].set_title('Weekly')
    axes[1].legend(title='Term', bbox_to_anchor=(1.05,1), loc='upper left')
    # Figure title
    fig.suptitle(title, fontsize=14, y=0.98)
    plt.tight_layout(rect=[0,0,1,0.95])
    if show:
        plt.show()

# ----------------------------------------------------------------------------
# 6) STL Decomposition (Raw & Normalized)
# ----------------------------------------------------------------------------
def prepare_monthly_series(
    counts_dict: Dict[str, int],
    full_index: pd.DatetimeIndex
) -> pd.Series:
    """Turn counts{YYYY-MM:count} → Series indexed by full_index, filling 0."""
    ser = pd.Series(counts_dict, dtype=float)
    if not isinstance(ser.index, pd.DatetimeIndex):
        ser.index = pd.to_datetime(ser.index.astype(str) + "-01")
    ser = ser.reindex(full_index, fill_value=0.0)
    ser.index.name = 'Month'
    return ser


def plot_stl_decomposition(
    series: pd.Series,
    title: str,
    period: int = 12,
    robust: bool = True,
    fig_num: Optional[int] = None,
    show: bool = True
) -> None:
    """
    Perform STL and plot Observed, Trend, Seasonal, Residual.
    """
    stl = STL(series, period=period, robust=robust).fit()
    fig, axes = plt.subplots(4,1,figsize=(12,9), sharex=True, num=fig_num)
    fig.suptitle(title, fontsize=16, y=0.99)
    labs = ['Observed','Trend','Seasonal','Residual']
    comps = [series, stl.trend, stl.seasonal, stl.resid]
    for ax, data, lab in zip(axes, comps, labs):
        ax.plot(data, lw=1.5)
        ax.set_ylabel(lab)
        ax.grid(which='major', linestyle='-', alpha=0.7)
        ax.grid(which='minor', linestyle='--', alpha=0.4)
    ax = axes[-1]
    ax.set_xlabel('Time')
    ax.xaxis.set_major_locator(mdates.YearLocator())
    ax.xaxis.set_major_formatter(mdates.DateFormatter('%Y'))
    ax.xaxis.set_minor_locator(mdates.MonthLocator(interval=3))
    plt.setp(ax.get_xticklabels(), rotation=45)
    plt.tight_layout(rect=[0,0,1,0.96])
    if show:
        plt.show()


def plot_stl_decomposition_dual(
    raw_series: pd.Series,
    normalized_series: pd.Series,
    title: str,
    period: int = 12,
    robust: bool = True,
    fig_num: Optional[int] = None,
    show: bool = True
) -> None:
    """
    Perform STL on raw and normalized (% share) series and plot side-by-side.
    Left column: raw counts; Right column: normalized share.
    """
    stl_raw = STL(raw_series, period=period, robust=robust).fit()
    stl_norm = STL(normalized_series, period=period, robust=robust).fit()

    fig, axes = plt.subplots(4, 2, figsize=(16, 9), sharex='col', num=fig_num)
    fig.suptitle(title, fontsize=16, y=0.99)
    labels = ['Observed', 'Trend', 'Seasonal', 'Residual']
    comps_raw = [raw_series, stl_raw.trend, stl_raw.seasonal, stl_raw.resid]
    comps_norm = [normalized_series, stl_norm.trend, stl_norm.seasonal, stl_norm.resid]

    colors = ['tab:blue', 'tab:orange', 'tab:green', 'tab:red']
    for row in range(4):
        color = colors[row]
        ax_l = axes[row, 0]
        ax_r = axes[row, 1]
        ax_l.plot(comps_raw[row], color=color, lw=1.5)
        ax_l.set_ylabel(labels[row])
        ax_l.grid(which='major', linestyle='-', alpha=0.7)
        ax_l.grid(which='minor', linestyle='--', alpha=0.4)
        ax_r.plot(comps_norm[row], color=color, lw=1.5)
        ax_r.grid(which='major', linestyle='-', alpha=0.7)
        ax_r.grid(which='minor', linestyle='--', alpha=0.4)

    # Format bottom axes
    for column in range(2):
        ax = axes[-1, column]
        ax.set_xlabel('Time')
        ax.xaxis.set_major_locator(mdates.YearLocator())
        ax.xaxis.set_major_formatter(mdates.DateFormatter('%Y'))
        ax.xaxis.set_minor_locator(mdates.MonthLocator(interval=3))
        plt.setp(ax.get_xticklabels(), rotation=45)

    # Column titles
    axes[0, 0].set_title('Raw')
    axes[0, 1].set_title('Normalized (% share)')

    plt.tight_layout(rect=[0,0,1,0.96])
    if show:
        plt.show()

# ----------------------------------------------------------------------------
# 7) Popularity vs Favorability Scatter
# ----------------------------------------------------------------------------
def plot_popularity_vs_favorability(
    mention_counts: Dict[str, int],
    score_sums: Dict[str, int],
    message_counts: Dict[str, int],
    title: str = "Popularity vs Favorability",
    fig_num: Optional[int] = None,
    show: bool = True
) -> None:
    """
    Scatter: x=total mentions (log scale), y=average score per message.
    """
    terms, xs, ys = [], [], []
    for term, total in mention_counts.items():
        if total > 0:
            terms.append(term)
            xs.append(total)
            msgs = message_counts.get(term, 0)
            ys.append((score_sums.get(term,0)/msgs) if msgs else 0)

    fig, ax = plt.subplots(figsize=(8,6), num=fig_num)
    ax.scatter(xs, ys, alpha=0.8)
    for x,y,t in zip(xs,ys,terms):
        ax.annotate(t, (x,y), xytext=(5,3), textcoords='offset points', fontsize=8)
    ax.set_xscale('log')
    ax.set_xlabel('Total Mentions (log scale)')
    ax.set_ylabel('Average Score')
    ax.set_title(title, fontsize=14)
    ax.grid(which='both', linestyle='--', alpha=0.4)
    plt.tight_layout()
    if show:
        plt.show()
