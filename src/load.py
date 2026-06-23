"""Load step: upsert cleaned prices, news, and signals into PostgreSQL.

Idempotent: re-running never duplicates or deletes rows, thanks to the
primary keys and ON CONFLICT clauses defined in db.py.
"""
import json

import pandas as pd
from psycopg2.extras import execute_values

from src.db import get_conn

RAW_NEWS = "data/raw/news.json"


def _f(x):
    """Convert numpy/NaN values to clean Python float or None for psycopg2."""
    return None if pd.isna(x) else float(x)


def upsert_prices(df):
    rows = [
        (r.symbol, r.date, _f(r.open), _f(r.high), _f(r.low), _f(r.close), int(r.volume))
        for r in df.itertuples(index=False)
    ]
    sql = """
        INSERT INTO prices (symbol, date, open, high, low, close, volume)
        VALUES %s
        ON CONFLICT (symbol, date) DO NOTHING
    """
    conn = get_conn()
    try:
        with conn, conn.cursor() as cur:
            execute_values(cur, sql, rows)
    finally:
        conn.close()
    print(f"prices: processed {len(rows)} rows (new inserted, existing skipped)")


def upsert_news(news):
    rows = [
        (n["symbol"], n.get("published") or None, n["headline"], n.get("source"))
        for n in news if n.get("headline")
    ]
    sql = """
        INSERT INTO news (symbol, published, headline, source)
        VALUES %s
        ON CONFLICT (symbol, headline) DO NOTHING
    """
    conn = get_conn()
    try:
        with conn, conn.cursor() as cur:
            execute_values(cur, sql, rows)
    finally:
        conn.close()
    print(f"news: processed {len(rows)} headlines")


def upsert_signals(df):
    rows = [
        (r.symbol, r.signal_date, r.call, _f(r.score), _f(r.hit_rate))
        for r in df.itertuples(index=False)
    ]
    sql = """
        INSERT INTO signals (symbol, signal_date, call, score, hit_rate)
        VALUES %s
        ON CONFLICT (symbol, signal_date) DO UPDATE
        SET call = EXCLUDED.call,
            score = EXCLUDED.score,
            hit_rate = EXCLUDED.hit_rate
    """
    conn = get_conn()
    try:
        with conn, conn.cursor() as cur:
            execute_values(cur, sql, rows)
    finally:
        conn.close()
    print(f"signals: processed {len(rows)} rows")


if __name__ == "__main__":
    from src import transform

    frames = transform.load_raw_prices()
    prices = transform.clean_prices(frames)
    signals = transform.add_signals(prices)
    upsert_prices(prices)
    upsert_signals(signals)

    try:
        with open(RAW_NEWS) as f:
            news = json.load(f)
        upsert_news(news)
    except FileNotFoundError:
        print("news: no news.json found, skipping")

    print("Load complete.")
