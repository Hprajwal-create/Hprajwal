import datetime as dt
from typing import Optional

import pandas as pd
import requests
import streamlit as st
import yfinance as yf

st.set_page_config(page_title="Stock Simple Brief", page_icon="📈", layout="wide")


def format_large_number(value: Optional[float]) -> str:
    if value is None or pd.isna(value):
        return "N/A"
    for suffix, divisor in [("T", 1_000_000_000_000), ("B", 1_000_000_000), ("M", 1_000_000), ("K", 1_000)]:
        if abs(value) >= divisor:
            return f"{value / divisor:,.2f}{suffix}"
    return f"{value:,.2f}"


def resolve_symbol(query: str) -> Optional[str]:
    if not query:
        return None

    cleaned = query.strip()
    if cleaned.isupper() and len(cleaned) <= 5:
        return cleaned

    url = "https://query1.finance.yahoo.com/v1/finance/search"
    try:
        response = requests.get(url, params={"q": cleaned, "quotes_count": 10, "news_count": 0}, timeout=10)
        response.raise_for_status()
        data = response.json()
        quotes = data.get("quotes", [])
        if not quotes:
            return None
        best = next((q for q in quotes if q.get("quoteType") == "EQUITY"), quotes[0])
        return best.get("symbol")
    except requests.RequestException:
        return None


def friendly_summary(info: dict) -> str:
    long_name = info.get("longName") or info.get("shortName") or "This company"
    sector = info.get("sector", "an unspecified sector")
    business = info.get("longBusinessSummary", "No business summary is available right now.")
    clipped = business[:360] + ("..." if len(business) > 360 else "")
    return f"{long_name} operates in {sector}. {clipped}"


def financial_table(df: pd.DataFrame, label: str) -> None:
    st.subheader(label)
    if df is None or df.empty:
        st.info("No recent data available.")
        return

    display = df.copy()
    display.columns = [c.strftime("%Y-%m-%d") if isinstance(c, dt.datetime) else str(c) for c in display.columns]
    st.dataframe(display.head(15).fillna("N/A"))


st.title("📈 Stock Simple Brief")
st.caption(
    "Type any stock ticker or company name (for example: Apple, TSLA, Tata Motors) and get a clear summary, latest news, and financial statements."
)

query = st.text_input("Enter stock name or ticker", placeholder="Example: Microsoft or MSFT")

if st.button("Get stock update", type="primary"):
    symbol = resolve_symbol(query)

    if not symbol:
        st.error("Could not find a stock for that search. Try a ticker (like AAPL) or a more specific company name.")
        st.stop()

    ticker = yf.Ticker(symbol)

    try:
        info = ticker.info
    except Exception:
        info = {}

    st.success(f"Showing results for: **{symbol}**")

    col1, col2, col3, col4 = st.columns(4)
    current = info.get("currentPrice") or info.get("regularMarketPrice")
    previous_close = info.get("previousClose")
    delta = None
    delta_pct = None
    if current and previous_close:
        delta = current - previous_close
        delta_pct = (delta / previous_close) * 100

    col1.metric("Current Price", f"{current:,.2f}" if current else "N/A", f"{delta:,.2f}" if delta else None)
    col2.metric("Day Change %", f"{delta_pct:,.2f}%" if delta_pct else "N/A")
    col3.metric("Market Cap", format_large_number(info.get("marketCap")))
    col4.metric("P/E Ratio", f"{info.get('trailingPE', 'N/A')}")

    st.markdown("### Plain-English company overview")
    st.write(friendly_summary(info))

    with st.expander("What these numbers mean"):
        st.markdown(
            """
- **Current Price**: latest known trading price.
- **Day Change %**: how much the price moved vs. yesterday's close.
- **Market Cap**: total value of all shares combined.
- **P/E Ratio**: how expensive a stock is compared with yearly profit.
            """
        )

    st.markdown("### Price trend (last month)")
    hist = ticker.history(period="1mo")
    if hist.empty:
        st.info("No recent price chart is available.")
    else:
        st.line_chart(hist["Close"])

    st.markdown("### Latest stock-related news")
    news_items = ticker.news or []
    if not news_items:
        st.info("No recent news was found.")
    else:
        for item in news_items[:8]:
            content = item.get("content", {})
            title = content.get("title") or item.get("title") or "Untitled"
            publisher = content.get("provider", {}).get("displayName") or "Unknown source"
            pub_date = content.get("pubDate")
            link = content.get("canonicalUrl", {}).get("url") or content.get("clickThroughUrl", {}).get("url")
            summary = content.get("summary") or ""
            st.markdown(f"**{title}**")
            st.caption(f"Source: {publisher} | Published: {pub_date or 'N/A'}")
            if summary:
                st.write(summary)
            if link:
                st.markdown(f"[Read more]({link})")
            st.divider()

    st.markdown("## Financial statements")
    tab1, tab2, tab3 = st.tabs(["Income Statement", "Balance Sheet", "Cash Flow"])

    with tab1:
        financial_table(ticker.financials, "Income statement (annual)")
    with tab2:
        financial_table(ticker.balance_sheet, "Balance sheet (annual)")
    with tab3:
        financial_table(ticker.cashflow, "Cash flow (annual)")
