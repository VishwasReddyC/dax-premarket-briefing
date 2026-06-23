## ETL stages

1. **Extract** — daily OHLCV for SAP, Siemens, BMW, Allianz, Munich Re, Mercedes-Benz and Deutsche Telekom via yfinance; recent headlines per stock scraped from Google News RSS. Raw snapshots saved to `data/raw/` for provenance.
2. **Transform** — pandas cleaning (types, timezone handling, de-duplication), then a 5/20-day moving-average crossover signal and a backtested hit rate (the share of past "bullish" days followed by a positive next-day return, on a held-out test slice).
3. **Load** — upsert into PostgreSQL with `ON CONFLICT` clauses, so the pipeline is idempotent: re-running never duplicates or deletes rows; history accumulates.
4. **Visualize** — matplotlib charts (latest-day movers, rebased relative performance) saved as PNGs.
5. **Briefing** — a styled HTML report (recap, signals table, charts, headlines) and a spoken MP3 narration via gTTS.
6. **Notify** — emails the report + charts + audio via SMTP; sends a failure-alert email if the pipeline errors.

## Setup

Prerequisites: Python 3, a running PostgreSQL server, and a Gmail App Password.

```bash
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt

createdb dax_briefing
python -m src.db

cp .env.example .env   # then fill in PostgreSQL + SMTP values
```

## Running

Step by step:

```bash
python -m src.run_step extract
python -m src.run_step transform
python -m src.run_step load
python -m src.run_step visualize
python -m src.run_step briefing
python -m src.run_step notify
```

With Airflow: place `dags/dax_briefing_dag.py` in your Airflow dags folder, run `airflow standalone`, open `http://localhost:8080`, unpause `dax_premarket_briefing`, and trigger it — or let it run on its weekday 07:00 schedule.

## Bonus components

- Virtual environment + `.env` for credential management
- `requirements.txt` with all dependencies
- Notification system — automatic failure-alert emails
- Spoken audio briefing — gTTS text-to-speech version of the report

## Notes & limitations

- Hit rates are backtested historical statistics, not predictions; next-day direction is close to a coin flip and results vary by stock.
- Local Airflow only runs scheduled jobs while the machine is on and Airflow is running.

## Author

VishwasReddyC — MADSC301 Business Intelligence, EU Business School Munich, Term 3 2025/26.
