import os
import psycopg2
from dotenv import load_dotenv

load_dotenv()


def get_conn():
    """Open a connection to the project database using values from .env."""
    return psycopg2.connect(
        host=os.getenv("PGHOST", "/tmp"),
        port=os.getenv("PGPORT", "5432"),
        dbname=os.getenv("PGDATABASE", "dax_briefing"),
        user=os.getenv("PGUSER", "vishwasreddy"),
        password=os.getenv("PGPASSWORD", "") or None,
    )


SCHEMA = """
CREATE TABLE IF NOT EXISTS prices (
    symbol  TEXT             NOT NULL,
    date    DATE             NOT NULL,
    open    DOUBLE PRECISION,
    high    DOUBLE PRECISION,
    low     DOUBLE PRECISION,
    close   DOUBLE PRECISION,
    volume  BIGINT,
    PRIMARY KEY (symbol, date)
);

CREATE TABLE IF NOT EXISTS news (
    symbol    TEXT NOT NULL,
    published TEXT,
    headline  TEXT NOT NULL,
    source    TEXT,
    PRIMARY KEY (symbol, headline)
);

CREATE TABLE IF NOT EXISTS signals (
    symbol      TEXT NOT NULL,
    signal_date DATE NOT NULL,
    call        TEXT,
    score       DOUBLE PRECISION,
    hit_rate    DOUBLE PRECISION,
    PRIMARY KEY (symbol, signal_date)
);
"""


def init_schema():
    conn = get_conn()
    try:
        with conn:
            with conn.cursor() as cur:
                cur.execute(SCHEMA)
        print("Tables ready: prices, news, signals")
    finally:
        conn.close()


if __name__ == "__main__":
    init_schema()
