"""CLI entrypoints for each pipeline step, so Airflow can run them one at a time."""
import json
import os
import sys

import pandas as pd

from src import extract, transform, load, visualize, briefing, notify

PROCESSED = "data/processed"


def step_extract():
    extract.fetch_prices()
    extract.fetch_news()


def step_transform():
    os.makedirs(PROCESSED, exist_ok=True)
    frames = transform.load_raw_prices()
    prices = transform.clean_prices(frames)
    signals = transform.add_signals(prices)
    prices.to_csv(f"{PROCESSED}/clean_prices.csv", index=False)
    signals.to_csv(f"{PROCESSED}/clean_signals.csv", index=False)
    print(f"transform: {len(prices)} price rows, {len(signals)} signals")


def step_load():
    prices = pd.read_csv(f"{PROCESSED}/clean_prices.csv")
    signals = pd.read_csv(f"{PROCESSED}/clean_signals.csv")
    load.upsert_prices(prices)
    load.upsert_signals(signals)
    with open("data/raw/news.json") as f:
        news = json.load(f)
    load.upsert_news(news)


def step_visualize():
    visualize.make_charts()


def step_briefing():
    briefing.build_briefing()


def step_notify():
    charts = [f"{PROCESSED}/movers.png", f"{PROCESSED}/performance.png"]
    notify.send_briefing(f"{PROCESSED}/briefing.html", f"{PROCESSED}/briefing.mp3", charts)


STEPS = {
    "extract": step_extract,
    "transform": step_transform,
    "load": step_load,
    "visualize": step_visualize,
    "briefing": step_briefing,
    "notify": step_notify,
}

if __name__ == "__main__":
    STEPS[sys.argv[1]]()
