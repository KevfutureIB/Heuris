# Heuris

World events ranked by economic risk, what they do to each stock sector, and a buy, hold or sell reading with a DCF for any company.

Open `index.html` in a browser. It works offline with the saved data. Live lookups need either the claude.ai version or a free Finnhub key.

## Refresh the saved data

1. `python3 fetch_data.py` pulls prices (Yahoo Finance) and filings (SEC EDGAR) into `market.json`.
2. Edit `data.json` for the ranked findings and `ratings.json` for analyst counts. Both are written by hand, with sources.
3. `python3 build.py` writes `index.html`. Do not edit `index.html` directly, edit `index.src.html`.

Research only, not financial advice.
