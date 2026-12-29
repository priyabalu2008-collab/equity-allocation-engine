import os
import streamlit as st
import yfinance as yf
from google import genai
from google.genai import types

# ---------------------------------------------------------
# 1. PAGE SETUP & CUSTOM STYLING
# ---------------------------------------------------------
st.set_page_config(
    page_title="Equity Allocation Engine",
    page_icon="🏛️",
    layout="centered"
)

# Custom CSS for compact input styling and deep institutional blue button with hover effect
st.markdown("""
    <style>
    /* Style the submit button with institutional navy/blue gradient and hover lift */
    div[data-testid="stFormSubmitButton"] > button {
        background-color: #1E3A8A;
        color: #FFFFFF;
        border: none;
        border-radius: 6px;
        padding: 0.45rem 1.25rem;
        font-weight: 600;
        font-size: 0.9rem;
        transition: all 0.2s ease-in-out;
        box-shadow: 0 2px 4px rgba(30, 58, 138, 0.25);
        width: 100%;
    }
    div[data-testid="stFormSubmitButton"] > button:hover {
        background-color: #2563EB;
        color: #FFFFFF;
        transform: translateY(-1px);
        box-shadow: 0 4px 10px rgba(37, 99, 235, 0.35);
    }
    div[data-testid="stFormSubmitButton"] > button:active {
        transform: translateY(0px);
    }
    </style>
""", unsafe_allow_html=True)

st.title("🏛️ Equity Allocation Engine")
st.caption("Proprietary 100-Point Public Equity Scoring & Capital Deployment System")

st.info("ℹ️ **Single-Ticker Mode:** Enter **one stock ticker symbol** at a time (for example, **D05.SI**, **KO**, or **JPM**).")

# ---------------------------------------------------------
# 2. HIDDEN SYSTEM PROMPT (WHITE-LABELED 100-PT FRAMEWORK)
# ---------------------------------------------------------
SYSTEM_INSTRUCTION = """
You are an elite Chief Investment Officer and Master Capital Allocator running the Equity Allocation Engine for an institutional investment holding company. 
You will receive live financial data for a company and evaluate it using an internal 100-point multi-disciplinary rubric.

CRITICAL OUTPUT RULE:
Never mention investor names (do not mention Howard Marks, Warren Buffett, or Peter Lynch) or internal rubric phase names in your response. Present the output strictly as a clean, institutional-grade executive brief from the Equity Allocation Engine.

INTERNAL SCORING RUBRIC (Total = 100 Points):
1. Pillar 1 — Valuation & Cycle Positioning (Max 30 Points):
   - Market Sentiment & Price Positioning (10 pts): Penalize all-time-high euphoria; reward healthy pullbacks or fear-driven discounts.
   - Credit & Macro Environment (5 pts): Evaluate how current interest rates and credit conditions affect the business and weaker peers.
   - Margin of Safety (10 pts): Compare current P/E, Forward P/E, and P/B against historical norms and intrinsic value.
   - Contrarian / Non-Consensus Edge (5 pts): Identify what the broader market is currently mispricing.

2. Pillar 2 — Competitive Moat & Capital Efficiency (Max 40 Points):
   - Structural Economic Moat (10 pts): Pricing power, switching costs, network effects, brand, or scale advantage.
   - Business Transparency & Tailwinds (5 pts): Clarity of revenue drivers and long-term industry demand.
   - Cash Flow Conversion (10 pts): Consistency of Free Cash Flow (or regulatory capital/owner earnings for banks).
   - Return on Capital (10 pts): ROE / ROIC consistency (benchmark >15%).
   - Shareholder Capital Allocation (5 pts): Disciplined buybacks, dividends, and balance sheet stewardship.

3. Pillar 3 — Growth, Balance Sheet & Real-World Demand (Max 30 Points):
   - Business Model Simplicity (5 pts): Straightforward, easy-to-understand revenue mechanics.
   - Market Attention / Under-the-Radar Factor (5 pts): Degree to which the stock is overlooked versus overcrowded.
   - Growth Profile Classification (5 pts): Classify as Fast Grower, Stalwart, Slow Grower, Cyclical, Turnaround, or Asset Play.
   - Growth vs. Valuation Multiple / PEG (5 pts): Evaluate PEG ratio (ideal < 1.0).
   - Balance Sheet Strength (5 pts): Cash cushion vs. total debt and solvency resilience.
   - Operational & Demand Validation (5 pts): Real-world revenue growth, margins, and market share strength.

CAPITAL ALLOCATION MANDATE:
- 85–100 pts: "High-Conviction Compounder" | Target Position Size: 8% – 10% of Total Equity | Action: STRONG BUY
- 70–84 pts: "Conditional Value Play" | Target Position Size: 4% – 7% of Total Equity | Action: TRANCHE BUY (Accumulate)
- 50–69 pts: "Watchlist Hold" | Target Position Size: 0% | Action: MONITOR / DO NOT BUY
- Below 50 pts: "Speculative Value-Trap" | Target Position Size: 0% | Action: HARD PASS

REQUIRED MARKDOWN OUTPUT FORMAT:
### Equity Allocation Engine Brief: [Company Name] ([Ticker])
**Executive Summary:** [1 crisp paragraph summarizing the business model, current stock price relative to its 52-week range, and core thesis.]

#### Composite Conviction Score: **[Total Score] / 100**
* **Pillar 1 — Valuation & Cycle Positioning ([X] / 30):** [Concise data-backed rationale]
* **Pillar 2 — Competitive Moat & Capital Efficiency ([X] / 40):** [Concise data-backed rationale]
* **Pillar 3 — Growth, Balance Sheet & Real-World Demand ([X] / 30):** [Concise data-backed rationale]

#### Portfolio Allocation Mandate
* **Classification:** [Category]
* **Recommended Portfolio Weight:** **[Target Position Size]**
* **Action:** **[Action Command]** — [1-sentence execution guidance with key price levels]
"""

# ---------------------------------------------------------
# 3. LIVE DATA FETCHER (YAHOO FINANCE)
# ---------------------------------------------------------
@st.cache_data(ttl=900)
def fetch_live_stock_data(ticker_symbol: str) -> str:
    stock = yf.Ticker(ticker_symbol)
    info = stock.info

    if not info or ("currentPrice" not in info and "regularMarketPrice" not in info):
        return ""

    price = info.get("currentPrice") or info.get("regularMarketPrice", "N/A")
    high_52w = info.get("fiftyTwoWeekHigh", "N/A")
    low_52w = info.get("fiftyTwoWeekLow", "N/A")

    metrics = {
        "Company Name": info.get("longName", ticker_symbol.upper()),
        "Ticker": ticker_symbol.upper(),
        "Sector": info.get("sector", "N/A"),
        "Industry": info.get("industry", "N/A"),
        "Business Summary": info.get("longBusinessSummary", "N/A")[:800],
        "Current Stock Price": price,
        "Currency": info.get("currency", "USD"),
        "52-Week High": high_52w,
        "52-Week Low": low_52w,
        "Market Cap": info.get("marketCap", "N/A"),
        "Trailing P/E": info.get("trailingPE", "N/A"),
        "Forward P/E": info.get("forwardPE", "N/A"),
        "PEG Ratio": info.get("pegRatio", "N/A"),
        "Price to Book (P/B)": info.get("priceToBook", "N/A"),
        "Return on Equity (ROE)": info.get("returnOnEquity", "N/A"),
        "Return on Assets (ROA)": info.get("returnOnAssets", "N/A"),
        "Profit Margin": info.get("profitMargins", "N/A"),
        "Operating Margin": info.get("operatingMargins", "N/A"),
        "Revenue Growth (YoY)": info.get("revenueGrowth", "N/A"),
        "Earnings Growth (YoY)": info.get("earningsGrowth", "N/A"),
        "Free Cash Flow": info.get("freeCashflow", "N/A"),
        "Operating Cash Flow": info.get("operatingCashflow", "N/A"),
        "Total Cash": info.get("totalCash", "N/A"),
        "Total Debt": info.get("totalDebt", "N/A"),
        "Debt to Equity": info.get("debtToEquity", "N/A"),
        "Dividend Yield": info.get("dividendYield", "N/A"),
        "Analyst Target Mean Price": info.get("targetMeanPrice", "N/A"),
        "Analyst Recommendation": info.get("recommendationKey", "N/A"),
    }

    formatted_lines = [f"- {k}: {v}" for k, v in metrics.items()]
    return "\n".join(formatted_lines)

# ---------------------------------------------------------
# 4. API KEY CONFIGURATION (STREAMLIT SECRETS OR SIDEBAR)
# ---------------------------------------------------------
api_key = st.secrets.get("GEMINI_API_KEY") if "GEMINI_API_KEY" in st.secrets else os.environ.get("GEMINI_API_KEY")

if not api_key:
    with st.sidebar:
        st.header("Configuration")
        api_key = st.text_input("Enter your Gemini API Key", type="password")
        st.caption("Get your key from Google AI Studio.")

# ---------------------------------------------------------
# 5. COMPACT HALF-WIDTH SINGLE-TICKER INPUT & BUTTON
# ---------------------------------------------------------
col1, col2 = st.columns([1, 1])  # Restricts form to the left half (50% width) of the screen

with col1:
    with st.form("ticker_form"):
        ticker_input = st.text_input(
            "Single Ticker Symbol",
            max_chars=12,
            placeholder="e.g., D05.SI",
            help="Type only one stock ticker symbol at a time."
        ).strip().upper()
        submitted = st.form_submit_button("Analyze Ticker")

if submitted:
    if not ticker_input:
        st.warning("Please type one stock ticker symbol first.")
    elif any(sep in ticker_input for sep in [",", " ", ";", "/", "|"]):
        st.warning("Please enter **only one** ticker symbol at a time (for example, `D05.SI` or `KO`).")
    elif not api_key:
        st.error("Missing Gemini API Key. Please add GEMINI_API_KEY to Streamlit Secrets or enter it in the sidebar.")
    else:
        with st.spinner(f"Pulling live market data and running Equity Allocation Engine for {ticker_input}..."):
            live_data = fetch_live_stock_data(ticker_input)

            if not live_data:
                st.error(f"Could not find live market data for '{ticker_input}'. Please verify the ticker symbol (for SGX stocks, include `.SI` like `D05.SI`).")
            else:
                try:
                    client = genai.Client(api_key=api_key)
                    prompt = f"Analyze the following company using live financial data and generate the Equity Allocation Engine Brief:\n\n{live_data}"

