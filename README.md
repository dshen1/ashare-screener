# A股市场筛选器 (A-Share Market Screener)

A local Streamlit web dashboard for screening the Chinese A-share market (~5,500 stocks across 上海/深圳/北京 exchanges).

## Features

- Realtime quotes for all A-shares (Tencent feed via akshare, with Sina fallback)
- Filters: exchange, board （主板/创业板/科创板/北交所）, ST & suspended exclusion, price, daily change, turnover rate, trading amount, market cap, PE(TTM), PB
- Sortable result table with red-up/green-down coloring (A-share convention) and CSV export
- Gainers/losers bar chart and turnover-vs-change bubble chart (bubble size = market cap)
- Per-stock detail view with 120-day price and volume history

## Setup

```bash
pip install -r requirements.txt
```

## Run

```bash
streamlit run app.py
```

Then open the local URL Streamlit prints (default http://localhost:8501).

## Notes

- Quotes move during A-share trading hours (Mon–Fri 09:30–11:30, 13:00–15:00 Beijing time); outside those hours prices are the latest close. The sidebar shows the fetch time and a manual refresh button; quotes are cached for 2 minutes to avoid rate-limiting the data feeds.
- PE/PB and market-cap fields come from the Tencent feed; if it is unreachable the app falls back to the Sina feed, which only provides price/volume data (valuation filters then match nothing).
- Eastmoney (push2) endpoints are intentionally not used because they frequently rate-limit by IP.

## Project layout

```
app.py               Streamlit UI
screener/data.py     data fetching, normalization, caching-friendly loaders
screener/screen.py   pure screening/filtering logic (ScreenParams + apply_screen)
tests/test_screen.py unit tests for the screening logic
```

## Tests

```bash
pytest tests/ -q
```
