# Heuris

World events ranked by economic risk, what they do to each stock sector, and a buy, hold or sell reading with a DCF for any company.

Open `index.html` in a browser. It works offline with the saved data. Live lookups need either the claude.ai version or a free Finnhub key.

## Where the data lives

There is no server or database. Saved prices, filings and findings are baked into `index.html` from `data.json`, `market.json` and `ratings.json`. Live scans and a Finnhub key, if you add one, stay in your browser's local storage.

## Refresh the saved data

1. `python3 fetch_data.py` pulls prices (Yahoo Finance) and filings (SEC EDGAR) into `market.json`.
2. Edit `data.json` for the ranked findings and `ratings.json` for analyst counts. Both are written by hand, with sources.
3. `python3 build.py` writes `index.html`. Do not edit `index.html` directly, edit `index.src.html`.

## Image credits

Earth imagery is NASA Blue Marble, from the `@freetiler/nasa-bluemarble` npm package. The night lights and cloud images come from the `three-globe` npm package (MIT).

Research only, not financial advice.
