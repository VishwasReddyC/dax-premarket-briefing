"""Briefing step: build a polished HTML report and a spoken-audio (MP3) version."""
import os
import base64
import datetime as dt
import warnings

import pandas as pd
from gtts import gTTS

from src.db import get_conn

warnings.filterwarnings("ignore", message=".*SQLAlchemy.*")
OUT_DIR = "data/processed"

COMPANY = {
    "SAP.DE": "SAP", "SIE.DE": "Siemens", "BMW.DE": "BMW", "ALV.DE": "Allianz",
    "MUV2.DE": "Munich Re", "MBG.DE": "Mercedes-Benz", "DTE.DE": "Deutsche Telekom",
}
# voice accent: "com"=US, "co.uk"=British, "com.au"=Australian, "co.in"=Indian English
TLD = "co.uk"


def _load():
    conn = get_conn()
    try:
        prices = pd.read_sql("SELECT * FROM prices ORDER BY symbol, date", conn)
        signals = pd.read_sql(
            "SELECT DISTINCT ON (symbol) * FROM signals ORDER BY symbol, signal_date DESC", conn)
        news = pd.read_sql("SELECT * FROM news ORDER BY symbol", conn)
    finally:
        conn.close()
    prices["date"] = pd.to_datetime(prices["date"])
    return prices, signals, news


def _recap(prices):
    prices = prices.sort_values(["symbol", "date"])
    prices["ret"] = prices.groupby("symbol")["close"].pct_change() * 100
    latest = prices.groupby("symbol").tail(1).dropna(subset=["ret"])
    closes = prices.groupby("symbol").tail(1).set_index("symbol")["close"]
    if latest.empty:
        return None, None, closes
    top = latest.loc[latest["ret"].idxmax()]
    low = latest.loc[latest["ret"].idxmin()]
    return (top["symbol"], top["ret"]), (low["symbol"], low["ret"]), closes


def _img_data_uri(path):
    if not os.path.exists(path):
        return None
    with open(path, "rb") as f:
        return "data:image/png;base64," + base64.b64encode(f.read()).decode()


def _narration(top, low, signals):
    today = dt.date.today().strftime("%A, %d %B")

    def names(call):
        syms = signals[signals["call"] == call]["symbol"].tolist()
        return [COMPANY.get(s, s.replace(".DE", "")) for s in syms]

    def join(xs):
        if len(xs) > 1:
            return ", ".join(xs[:-1]) + " and " + xs[-1]
        return xs[0] if xs else ""

    bulls, bears = names("bullish"), names("bearish")
    parts = [f"Hello sir. Here is your DAX pre-market briefing for {today}."]
    if bulls:
        parts.append(f"Going into today's session, the signals look bullish on {join(bulls)}.")
    if bears:
        parts.append(f"The signals look bearish on {join(bears)}.")
    parts.append("This is an academic exercise, and not financial advice.")
    return " ".join(parts)


def _card(label, value, sub, color):
    return (f'<td style="padding:6px;width:33%;">'
            f'<div style="background:#fff;border:1px solid #e7e7e2;border-radius:10px;padding:14px;">'
            f'<div style="font-size:11px;color:#8a8a82;text-transform:uppercase;letter-spacing:.04em;">{label}</div>'
            f'<div style="font-size:21px;font-weight:600;color:{color};margin-top:4px;">{value}</div>'
            f'<div style="font-size:12px;color:#8a8a82;margin-top:2px;">{sub}</div>'
            f'</div></td>')


def _html(top, low, signals, news, closes):
    today = dt.date.today().strftime("%A, %d %B %Y")
    n_bull = int((signals["call"] == "bullish").sum())
    n_bear = int((signals["call"] == "bearish").sum())

    top_card = _card("Top mover", top[0].replace(".DE", ""), f"{top[1]:+.1f}% yesterday", "#1d9e75") if top else ""
    low_card = _card("Laggard", low[0].replace(".DE", ""), f"{low[1]:+.1f}% yesterday", "#d85a30") if low else ""
    call_card = _card("Signals", f"{n_bull} / {n_bear}", "bullish / bearish", "#2c2c2a")

    rows = ""
    for i, (_, r) in enumerate(signals.iterrows()):
        bg = "#faf9f5" if i % 2 else "#ffffff"
        hit = f"{r['hit_rate']*100:.0f}%" if pd.notna(r["hit_rate"]) else "&mdash;"
        score = f"{r['score']:+.2f}" if pd.notna(r["score"]) else "&mdash;"
        c = closes.get(r["symbol"])
        close_s = f"&euro;{c:,.2f}" if pd.notna(c) else "&mdash;"
        styles = {"bullish": ("#e1f5ee", "#0f6e56"), "bearish": ("#faece7", "#993c1d")}
        bgc, fgc = styles.get(r["call"], ("#f1efe8", "#5f5e5a"))
        badge = (f'<span style="background:{bgc};color:{fgc};padding:3px 10px;'
                 f'border-radius:12px;font-size:12px;font-weight:600;">{r["call"]}</span>')
        rows += (f'<tr style="background:{bg};">'
                 f'<td style="padding:10px 14px;font-weight:600;">{r["symbol"]}</td>'
                 f'<td style="padding:10px 14px;">{badge}</td>'
                 f'<td style="padding:10px 14px;text-align:right;">{close_s}</td>'
                 f'<td style="padding:10px 14px;text-align:right;">{score}</td>'
                 f'<td style="padding:10px 14px;text-align:right;">{hit}</td></tr>')

    charts = ""
    for path in (f"{OUT_DIR}/movers.png", f"{OUT_DIR}/performance.png"):
        uri = _img_data_uri(path)
        if uri:
            charts += f'<img src="{uri}" style="width:100%;border:1px solid #e7e7e2;border-radius:10px;margin:8px 0;">'

    headlines = ""
    for _, n in news.head(10).iterrows():
        sym = n["symbol"].replace(".DE", "")
        headlines += (f'<li style="margin:7px 0;">'
                      f'<span style="background:#eeedfe;color:#534ab7;padding:1px 7px;'
                      f'border-radius:8px;font-size:11px;">{sym}</span> {n["headline"]}</li>')

    return f"""<!DOCTYPE html><html><head><meta charset="utf-8"></head>
<body style="margin:0;background:#f1efe8;font-family:-apple-system,Arial,sans-serif;color:#2c2c2a;">
<div style="max-width:680px;margin:0 auto;padding:20px;">
  <div style="background:#1d2330;border-radius:14px;padding:24px;color:#fff;">
    <div style="font-size:22px;font-weight:700;">DAX Pre-Market Briefing</div>
    <div style="font-size:14px;color:#b9c0cc;margin-top:4px;">{today} &middot; generated before XETRA open</div>
  </div>
  <table width="100%" cellspacing="0" cellpadding="0" style="margin-top:10px;"><tr>{top_card}{low_card}{call_card}</tr></table>
  <h3 style="margin:24px 0 6px;">Today's signals</h3>
  <table width="100%" cellspacing="0" cellpadding="0" style="border:1px solid #e7e7e2;border-radius:10px;border-collapse:separate;overflow:hidden;font-size:14px;">
    <tr style="background:#2c2c2a;color:#fff;text-align:left;">
      <th style="padding:10px 14px;">Stock</th><th style="padding:10px 14px;">Call</th>
      <th style="padding:10px 14px;text-align:right;">Close</th>
      <th style="padding:10px 14px;text-align:right;">Score</th>
      <th style="padding:10px 14px;text-align:right;">Hit rate</th>
    </tr>{rows}
  </table>
  <h3 style="margin:24px 0 6px;">Charts</h3>{charts}
  <h3 style="margin:24px 0 6px;">Latest headlines</h3>
  <ul style="padding-left:18px;font-size:14px;">{headlines}</ul>
  <p style="color:#999;font-size:12px;margin-top:24px;border-top:1px solid #e7e7e2;padding-top:12px;">
    Academic exercise &mdash; not financial advice. Hit rate is a backtested historical statistic, not a prediction.
  </p>
</div></body></html>"""


def build_briefing(out_dir=OUT_DIR):
    os.makedirs(out_dir, exist_ok=True)
    prices, signals, news = _load()
    top, low, closes = _recap(prices)

    audio_path = f"{out_dir}/briefing.mp3"
    gTTS(text=_narration(top, low, signals), lang="en", tld=TLD).save(audio_path)

    html_path = f"{out_dir}/briefing.html"
    with open(html_path, "w") as f:
        f.write(_html(top, low, signals, news, closes))

    return html_path, audio_path


if __name__ == "__main__":
    html_path, audio_path = build_briefing()
    print("Report:", html_path)
    print("Audio: ", audio_path)
