"""Transform step: clean prices into a tidy table and compute trading signals."""
import glob
import os

import pandas as pd

RAW_DIR = "data/raw"


def clean_prices(frames):
    """Combine per-ticker price frames into one tidy long DataFrame.

    frames: {ticker: DataFrame from yfinance or a raw CSV}
    returns columns: symbol, date, open, high, low, close, volume
    """
    rows = []
    for ticker, df in frames.items():
        d = df.reset_index()
        date_col = "Date" if "Date" in d.columns else d.columns[0]
        d = d.rename(columns={
            date_col: "date", "Open": "open", "High": "high",
            "Low": "low", "Close": "close", "Volume": "volume",
        })
        d = d[["date", "open", "high", "low", "close", "volume"]].copy()

        d["date"] = pd.to_datetime(d["date"].astype(str).str[:10], errors="coerce").dt.date

        for col in ["open", "high", "low", "close"]:
            d[col] = pd.to_numeric(d[col], errors="coerce")
        d["volume"] = pd.to_numeric(d["volume"], errors="coerce").fillna(0).astype("int64")

        d["symbol"] = ticker
        d = d.dropna(subset=["close"])
        rows.append(d)

    out = pd.concat(rows, ignore_index=True)
    out = out.drop_duplicates(subset=["symbol", "date"])
    return out[["symbol", "date", "open", "high", "low", "close", "volume"]]


def add_signals(prices, short=5, long=20, test_frac=0.3):
    """Per symbol: a moving-average crossover signal + a backtested hit rate.

    hit_rate = share of past 'bullish' days followed by a positive next-day
    return, measured ONLY on a held-out recent slice (an honest backtest).
    Returns columns: symbol, signal_date, call, score, hit_rate
    """
    sig_rows = []
    for sym, g in prices.groupby("symbol"):
        g = g.sort_values("date").copy()
        g["ma_s"] = g["close"].rolling(short).mean()
        g["ma_l"] = g["close"].rolling(long).mean()
        g["signal"] = (g["ma_s"] > g["ma_l"]).map({True: "bullish", False: "bearish"})
        g["next_ret"] = g["close"].shift(-1) / g["close"] - 1

        valid = g.dropna(subset=["ma_l", "next_ret"])
        cut = int(len(valid) * (1 - test_frac))
        test = valid.iloc[cut:]
        bull = test[test["signal"] == "bullish"]
        hit = (bull["next_ret"] > 0).mean() if len(bull) else None

        latest = g.iloc[-1]
        has_ma = pd.notna(latest["ma_s"]) and pd.notna(latest["ma_l"])
        sig_rows.append({
            "symbol": sym,
            "signal_date": latest["date"],
            "call": latest["signal"] if has_ma else "neutral",
            "score": float(latest["ma_s"] - latest["ma_l"]) if has_ma else None,
            "hit_rate": round(float(hit), 3) if hit is not None and pd.notna(hit) else None,
        })
    return pd.DataFrame(sig_rows)


def load_raw_prices(raw_dir=RAW_DIR):
    """Reload the raw price CSVs saved by extract.py (handy for offline testing)."""
    frames = {}
    for path in glob.glob(f"{raw_dir}/prices_*.csv"):
        ticker = os.path.basename(path).replace("prices_", "").replace(".csv", "")
        frames[ticker] = pd.read_csv(path, index_col=0)
    return frames


if __name__ == "__main__":
    frames = load_raw_prices()
    prices = clean_prices(frames)
    print(f"Cleaned prices: {len(prices)} rows, {prices['symbol'].nunique()} symbols")
    print(prices.tail(3).to_string(index=False))
    signals = add_signals(prices)
    print("\nSignals:")
    print(signals.to_string(index=False))
