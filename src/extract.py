"""Extract step: fetch German stock prices (yfinance) and scrape news headlines.

This module only FETCHES data and saves a raw copy to data/raw for provenance.
It does not clean or load anything — that's transform.py and load.py.
"""
import os
import json
import time

import yfinance as yf
import requests
from bs4 import BeautifulSoup

# German blue-chips. Munich-HQ ones: Siemens, BMW, Allianz, Munich Re.
# ticker (Yahoo/XETRA) -> company name
SYMBOLS = {
    "SAP.DE": "SAP",
    "SIE.DE": "Siemens",
    "BMW.DE": "BMW",
    "ALV.DE": "Allianz",
    "MUV2.DE": "Munich Re",
    "MBG.DE": "Mercedes-Benz",
    "DTE.DE": "Deutsche Telekom",
}

RAW_DIR = "data/raw"
HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
        "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0 Safari/537.36"
    )
}


def fetch_prices(period="1y"):
    """Download daily OHLCV history for each stock. Returns {ticker: DataFrame}."""
    os.makedirs(RAW_DIR, exist_ok=True)
    frames = {}
    for ticker in SYMBOLS:
        df = yf.Ticker(ticker).history(period=period, interval="1d")
        if df.empty:
            print(f"  no price data for {ticker}")
            continue
        frames[ticker] = df
        df.to_csv(f"{RAW_DIR}/prices_{ticker}.csv")  # raw snapshot
        print(f"  {ticker}: {len(df)} rows")
        time.sleep(1)  # be gentle with the source
    return frames


def fetch_news(max_items=5):
    """Scrape recent headlines per stock from Google News RSS. Returns list of dicts."""
    os.makedirs(RAW_DIR, exist_ok=True)
    all_news = []
    for ticker, name in SYMBOLS.items():
        query = name.replace(" ", "+") + "+stock"
        url = f"https://news.google.com/rss/search?q={query}&hl=en-US&gl=US&ceid=US:en"
        try:
            resp = requests.get(url, headers=HEADERS, timeout=15)
            resp.raise_for_status()
            soup = BeautifulSoup(resp.content, "html.parser")
            items = soup.find_all("item")[:max_items]
            for it in items:
                title = it.find("title")
                pub = it.find("pubdate")
                src = it.find("source")
                if title and title.text.strip():
                    all_news.append({
                        "symbol": ticker,
                        "headline": title.text.strip(),
                        "published": pub.text.strip() if pub else "",
                        "source": src.text.strip() if src else "Google News",
                    })
            print(f"  {ticker}: {len(items)} headlines")
            time.sleep(2)
        except Exception as e:
            print(f"  news fetch failed for {name}: {e}")
    with open(f"{RAW_DIR}/news.json", "w") as f:
        json.dump(all_news, f, indent=2)
    return all_news


if __name__ == "__main__":
    print("Fetching prices...")
    prices = fetch_prices()
    print("Fetching news...")
    news = fetch_news()
    print(f"\nDone. {len(prices)} stocks with prices, {len(news)} headlines.")
