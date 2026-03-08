# Stock Simple Brief

A beginner-friendly stock research app built with Streamlit.

Users can type a stock ticker or a company name and instantly get:
- A plain-English summary of the company
- Current market snapshot (price, daily change, market cap, P/E)
- Latest related news
- Core financial statements (income statement, balance sheet, cash flow)

## Run locally

```bash
pip install -r requirements.txt
streamlit run app.py
```

## Notes

- Data comes from Yahoo Finance endpoints via `yfinance`.
- News and financial statements depend on data availability for each stock.
