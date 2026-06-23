"""Visualization step: generate chart PNGs from the database for the briefing."""
import os
import warnings

import matplotlib
matplotlib.use("Agg")  # headless backend: no GUI window needed in the pipeline
import matplotlib.pyplot as plt
import pandas as pd

from src.db import get_conn

warnings.filterwarnings("ignore", message=".*SQLAlchemy.*")
OUT_DIR = "data/processed"


def _load():
    conn = get_conn()
    try:
        prices = pd.read_sql("SELECT * FROM prices ORDER BY symbol, date", conn)
    finally:
        conn.close()
    prices["date"] = pd.to_datetime(prices["date"])
    prices = prices.sort_values(["symbol", "date"])
    prices["daily_return"] = prices.groupby("symbol")["close"].pct_change()
    return prices


def make_charts(out_dir=OUT_DIR):
    os.makedirs(out_dir, exist_ok=True)
    prices = _load()
    paths = []

    # 1) Latest-day movers
    latest = (prices.groupby("symbol").tail(1)
              .set_index("symbol")["daily_return"].mul(100).sort_values())
    fig, ax = plt.subplots(figsize=(8, 4))
    colors = ["#1d9e75" if v >= 0 else "#d85a30" for v in latest]
    ax.barh(latest.index, latest.values, color=colors)
    ax.axvline(0, color="gray", linewidth=0.8)
    ax.set_title(f"DAX movers — % change on {prices['date'].max():%d %b %Y}")
    ax.set_xlabel("% change")
    fig.tight_layout()
    p = f"{out_dir}/movers.png"
    fig.savefig(p, dpi=120)
    plt.close(fig)
    paths.append(p)

    # 2) Relative performance (rebased to 100)
    fig, ax = plt.subplots(figsize=(9, 5))
    for sym, g in prices.groupby("symbol"):
        g = g.sort_values("date")
        ax.plot(g["date"], g["close"] / g["close"].iloc[0] * 100, label=sym)
    ax.set_title("Relative performance (rebased to 100 at start)")
    ax.set_ylabel("Index (start = 100)")
    ax.legend(fontsize=8, ncol=2)
    ax.grid(alpha=0.3)
    fig.tight_layout()
    p = f"{out_dir}/performance.png"
    fig.savefig(p, dpi=120)
    plt.close(fig)
    paths.append(p)

    return paths


if __name__ == "__main__":
    paths = make_charts()
    print("Saved charts:")
    for p in paths:
        print(" ", p)
