"""
WACC Calculator - Page 1 of DCF Valuation Platform

⚠️ CRITICAL TROUBLESHOOTING NOTE:
If this page returns errors like "'str' object has no attribute 'name'" or empty data:
1. First check: Is Yahoo Finance blocking requests?
   Test: python -c "import yfinance as yf; print(len(yf.Ticker('MSFT').history(period='1mo')))"
2. If blocked, upgrade yfinance: pip install --upgrade yfinance
3. Minimum required version: yfinance>=0.2.66
4. See CLAUDE.md Troubleshooting section for details

This issue has occurred multiple times - always check Yahoo Finance blocking FIRST!
"""

import streamlit as st
import pandas as pd
import numpy as np
import yfinance as yf
import statsmodels.api as sm
import matplotlib.pyplot as plt
import time

# Page configuration
st.set_page_config(
    page_title="WACC Calculator",
    page_icon="📊",
    layout="wide"
)

# Title and description
st.title("📊 Weighted Average Cost of Capital (WACC) Calculator")
st.markdown("""
This application calculates the **Weighted Average Cost of Capital (WACC)** for any publicly traded company.

**WACC Formula:** `WACC = wₑ × kₑ + w_d × k_d × (1-t)`

Where:
- **wₑ** = Weight of Equity
- **kₑ** = Cost of Equity (calculated using CAPM)
- **w_d** = Weight of Debt
- **k_d** = Cost of Debt
- **t** = Marginal Tax Rate

**Data Sources:**
- Company fundamentals, stock prices & S&P 500 Index: Yahoo Finance
- Risk-free rate: Manual input (to avoid rate limits)
""")

st.divider()

# Sidebar for inputs
st.sidebar.header("⚙️ Input Parameters")

# Manual risk-free rate input
rf_manual = st.sidebar.number_input(
    "Risk-Free Rate (10-year Treasury)",
    value=0.0415,
    format="%.4f",
    help="Current 10-year Treasury yield as a decimal (e.g., 0.0415 for 4.15%). Check https://fred.stlouisfed.org/series/GS10"
)

ticker = st.sidebar.text_input("Stock Ticker", value="MSFT", help="Enter a valid stock ticker symbol")
firm_rating = st.sidebar.selectbox(
    "Credit Rating",
    ["Aaa/AAA", "Aa2/AA", "A1/A+", "A2/A", "A3/A-", "Baa2/BBB", "Ba1/BB+", "Ba2/BB", 
     "B1/B+", "B2/B", "B3/B-", "Caa/CCC", "Ca2/CC", "C2/C", "D2/D"],
    help="Select the firm's credit rating"
)
emrp = st.sidebar.number_input("Equity Market Risk Premium (EMRP)", value=0.05, format="%.4f")
marg_tax_rate = st.sidebar.number_input("Marginal Tax Rate", value=0.25, format="%.4f")

# Credit spreads lookup table
credit_spreads = [
    {"GreaterThan": -100000, "LessThan": 0.199999, "Rating": "D2/D", "Spread": 19.00},
    {"GreaterThan": 0.2, "LessThan": 0.649999, "Rating": "C2/C", "Spread": 15.50},
    {"GreaterThan": 0.65, "LessThan": 0.799999, "Rating": "Ca2/CC", "Spread": 10.10},
    {"GreaterThan": 0.8, "LessThan": 1.249999, "Rating": "Caa/CCC", "Spread": 7.28},
    {"GreaterThan": 1.25, "LessThan": 1.499999, "Rating": "B3/B-", "Spread": 4.42},
    {"GreaterThan": 1.5, "LessThan": 1.749999, "Rating": "B2/B", "Spread": 3.00},
    {"GreaterThan": 1.75, "LessThan": 1.999999, "Rating": "B1/B+", "Spread": 2.61},
    {"GreaterThan": 2, "LessThan": 2.249999, "Rating": "Ba2/BB", "Spread": 1.83},
    {"GreaterThan": 2.25, "LessThan": 2.499999, "Rating": "Ba1/BB+", "Spread": 1.55},
    {"GreaterThan": 2.5, "LessThan": 2.999999, "Rating": "Baa2/BBB", "Spread": 1.20},
    {"GreaterThan": 3, "LessThan": 4.249999, "Rating": "A3/A-", "Spread": 1.00},
    {"GreaterThan": 4.25, "LessThan": 5.499999, "Rating": "A2/A", "Spread": 0.85},
    {"GreaterThan": 5.5, "LessThan": 6.499999, "Rating": "A1/A+", "Spread": 0.77},
    {"GreaterThan": 6.5, "LessThan": 8.499999, "Rating": "Aa2/AA", "Spread": 0.60},
    {"GreaterThan": 8.5, "LessThan": 100000, "Rating": "Aaa/AAA", "Spread": 0.45}
]

def find_spread_for_rating(rating, credit_spreads):
    """Find credit spread for a given rating"""
    for item in credit_spreads:
        if rating in item["Rating"]:
            return item["Spread"]/100
    return None

@st.cache_data(ttl=3600)  # Cache for 1 hour
def get_ticker_info_cached(ticker_symbol):
    """Cached function to get ticker info from Yahoo Finance"""
    ticker_obj = yf.Ticker(ticker_symbol)
    info = ticker_obj.info
    if 'marketCap' not in info or info['marketCap'] is None:
        raise Exception(f"Could not retrieve market cap for {ticker_symbol}. Please verify the ticker symbol.")
    return {
        'marketCap': info.get('marketCap'),
        'totalDebt': info.get('totalDebt')
    }

@st.cache_data(ttl=3600)  # Cache for 1 hour
def download_historical_data_cached(ticker_symbol, period='5y', interval='1mo'):
    """Cached function to download historical price data"""
    ticker_obj = yf.Ticker(ticker_symbol)
    data = ticker_obj.history(period=period, interval=interval, auto_adjust=True)
    return data

def get_ticker_with_retry(ticker, max_retries=3, delay=5):
    """Get ticker data with retry logic to handle rate limiting"""
    for attempt in range(max_retries):
        try:
            info = get_ticker_info_cached(ticker)
            return info
        except Exception as e:
            error_str = str(e).lower()
            # Check for rate limiting or JSON errors (which often indicate rate limiting)
            is_rate_limit = "429" in error_str or "expecting value" in error_str or "json" in error_str

            if is_rate_limit and attempt < max_retries - 1:
                wait_time = delay * (attempt + 1) * 2  # Longer exponential backoff
                st.warning(f"⏳ Rate limit detected. Waiting {wait_time} seconds before retry {attempt + 2}/{max_retries}...")
                time.sleep(wait_time)
                # Clear cache on rate limit and retry
                st.cache_data.clear()
                continue
            elif is_rate_limit:
                raise Exception("⚠️ Yahoo Finance rate limit reached. Please wait 5-10 minutes and try again. This is a temporary limitation of the free Yahoo Finance API.")
            raise e

# Calculate button
if st.sidebar.button("Calculate WACC", type="primary"):
    try:
        with st.spinner("Calculating WACC..."):
            # Use manual risk-free rate
            rf = rf_manual

            # Get company data (cached)
            ticker_info = get_ticker_with_retry(ticker)
            scale_factor = 1000000

            market_cap = ticker_info['marketCap']/scale_factor
            total_debt = ticker_info['totalDebt']/scale_factor

            # Calculate weights
            w_E = market_cap / (market_cap + total_debt)
            w_D = 1 - w_E

            # Calculate Beta using regression - download data from Yahoo Finance (cached)
            index_symbol = '^GSPC'
            stock_data = download_historical_data_cached(ticker, period='5y', interval='1mo')
            index_data = download_historical_data_cached(index_symbol, period='5y', interval='1mo')

            # Ticker().history() returns simple columns, not multi-level
            stock_returns = stock_data['Close'].pct_change().dropna() - rf/12
            index_returns = index_data['Close'].pct_change().dropna() - rf/12

            X = sm.add_constant(index_returns)
            model = sm.OLS(stock_returns, X)
            results = model.fit()

            beta = results.params.iloc[1]
            beta_upper = results.conf_int().iloc[1,1]
            beta_lower = results.conf_int().iloc[1,0]

            # Calculate cost of equity
            cost_of_equity = rf + beta * emrp
            k_E_upper = rf + beta_upper * emrp
            k_E_lower = rf + beta_lower * emrp

            # Calculate cost of debt
            credit_spread = find_spread_for_rating(firm_rating, credit_spreads)
            cost_of_debt = rf + credit_spread

            # Calculate WACC
            wacc = (w_E * cost_of_equity) + (w_D * cost_of_debt * (1 - marg_tax_rate))
            wacc_upper = (w_E * k_E_upper) + (w_D * cost_of_debt * (1 - marg_tax_rate))
            wacc_lower = (w_E * k_E_lower) + (w_D * cost_of_debt * (1 - marg_tax_rate))

            # Store all results in session state
            st.session_state['calculated'] = True
            st.session_state['ticker'] = ticker
            st.session_state['rf'] = rf
            st.session_state['emrp'] = emrp
            st.session_state['marg_tax_rate'] = marg_tax_rate
            st.session_state['market_cap'] = market_cap
            st.session_state['total_debt'] = total_debt
            st.session_state['w_E'] = w_E
            st.session_state['w_D'] = w_D
            st.session_state['beta'] = beta
            st.session_state['beta_upper'] = beta_upper
            st.session_state['beta_lower'] = beta_lower
            st.session_state['cost_of_equity'] = cost_of_equity
            st.session_state['credit_spread'] = credit_spread
            st.session_state['cost_of_debt'] = cost_of_debt
            st.session_state['wacc'] = wacc
            st.session_state['wacc_upper'] = wacc_upper
            st.session_state['wacc_lower'] = wacc_lower
            st.session_state['stock_returns'] = stock_returns
            st.session_state['index_returns'] = index_returns
            st.session_state['results'] = results

    except Exception as e:
        st.error(f"❌ Error calculating WACC: {str(e)}")
        st.info("Please check that the ticker symbol is valid and try again.")

# Display results from session state (persists across slider changes)
if st.session_state.get('calculated', False):
    # Retrieve values from session state
    ticker = st.session_state['ticker']
    rf = st.session_state['rf']
    emrp = st.session_state['emrp']
    marg_tax_rate = st.session_state['marg_tax_rate']
    market_cap = st.session_state['market_cap']
    total_debt = st.session_state['total_debt']
    w_E = st.session_state['w_E']
    w_D = st.session_state['w_D']
    beta = st.session_state['beta']
    beta_upper = st.session_state['beta_upper']
    beta_lower = st.session_state['beta_lower']
    cost_of_equity = st.session_state['cost_of_equity']
    credit_spread = st.session_state['credit_spread']
    cost_of_debt = st.session_state['cost_of_debt']
    wacc = st.session_state['wacc']
    wacc_upper = st.session_state['wacc_upper']
    wacc_lower = st.session_state['wacc_lower']
    stock_returns = st.session_state['stock_returns']
    index_returns = st.session_state['index_returns']
    results = st.session_state['results']

    st.success(f"✅ Successfully calculated WACC for {ticker}")

    # Interactive Beta Adjustment
    st.markdown("### 🎚️ Interactive Beta Adjustment")
    st.markdown("Adjust the beta within its 95% confidence interval to see how it affects WACC:")

    beta_adjusted = st.slider(
        "Beta",
        min_value=float(beta_lower),
        max_value=float(beta_upper),
        value=float(beta),
        step=0.001,
        format="%.4f",
        help="Slide to adjust beta within the 95% confidence interval"
    )

    # Recalculate with adjusted beta
    cost_of_equity_adjusted = rf + beta_adjusted * emrp
    wacc_adjusted = (w_E * cost_of_equity_adjusted) + (w_D * cost_of_debt * (1 - marg_tax_rate))

    # Key metrics at the top
    col1, col2, col3, col4 = st.columns(4)
    with col1:
        st.metric("Beta (Adjusted)", f"{beta_adjusted:.4f}",
                 delta=f"{beta_adjusted - beta:.4f}" if beta_adjusted != beta else None)
    with col2:
        st.metric("WACC (Adjusted)", f"{wacc_adjusted:.2%}",
                 delta=f"{wacc_adjusted - wacc:.2%}" if beta_adjusted != beta else None)
    with col3:
        st.metric("WACC (Point Est.)", f"{wacc:.2%}")
    with col4:
        st.metric("WACC Range", f"{wacc_lower:.2%} - {wacc_upper:.2%}")

    st.divider()

    # Detailed breakdown
    st.subheader("📈 Detailed Calculations")

    # Capital structure
    col1, col2 = st.columns(2)
    with col1:
        st.markdown("### Capital Structure")
        cap_structure = pd.DataFrame({
            'Component': ['Market Cap', 'Total Debt', 'Total Value'],
            'Value ($M)': [f"${market_cap:,.2f}", f"${total_debt:,.2f}", f"${market_cap + total_debt:,.2f}"],
            'Weight': [f"{w_E:.2%}", f"{w_D:.2%}", "100.00%"]
        })
        st.dataframe(cap_structure, hide_index=True, use_container_width=True)

    with col2:
        st.markdown("### Cost Components")
        cost_components = pd.DataFrame({
            'Component': ['Risk-Free Rate', 'Beta (Adjusted)', 'EMRP', 'Cost of Equity (Adj.)', 'Credit Spread', 'Cost of Debt'],
            'Value': [f"{rf:.2%}", f"{beta_adjusted:.4f}", f"{emrp:.2%}", f"{cost_of_equity_adjusted:.2%}", f"{credit_spread:.2%}", f"{cost_of_debt:.2%}"]
        })
        st.dataframe(cost_components, hide_index=True, use_container_width=True)

    # Beta regression visualization
    st.markdown("### 📊 Beta Regression Analysis")
    fig, ax = plt.subplots(figsize=(10, 6))
    ax.scatter(index_returns, stock_returns, alpha=0.5, s=30)

    # Add regression line
    x_line = np.linspace(index_returns.min(), index_returns.max(), 100)
    y_line = results.params.iloc[0] + results.params.iloc[1] * x_line
    ax.plot(x_line, y_line, 'r-', linewidth=2, label=f'Beta = {beta:.4f}')

    ax.set_xlabel('Market Returns (S&P 500)', fontsize=12)
    ax.set_ylabel(f'{ticker} Returns', fontsize=12)
    ax.set_title(f'Beta Regression: {ticker} vs S&P 500', fontsize=14, fontweight='bold')
    ax.legend()
    ax.grid(True, alpha=0.3)

    st.pyplot(fig)

    # WACC confidence intervals
    st.markdown("### 📊 WACC Summary")
    wacc_summary_df = pd.DataFrame({
        'Estimate': ['Lower CI (95%)', 'WACC (Point Est.)', 'WACC (Adjusted)', 'Upper CI (95%)'],
        'Value': [f"{wacc_lower:.2%}", f"{wacc:.2%}", f"{wacc_adjusted:.2%}", f"{wacc_upper:.2%}"],
        'Beta': [f"{beta_lower:.4f}", f"{beta:.4f}", f"{beta_adjusted:.4f}", f"{beta_upper:.4f}"]
    })
    st.dataframe(wacc_summary_df, hide_index=True, use_container_width=True)

    # Formula breakdown
    with st.expander("🔍 See WACC Calculation Details (Using Adjusted Beta)"):
        st.markdown(f"""
        **WACC Calculation:**

        WACC = wₑ × kₑ + w_d × k_d × (1-t)

        **Using Adjusted Beta ({beta_adjusted:.4f}):**

        Cost of Equity = rf + β × EMRP = {rf:.4f} + {beta_adjusted:.4f} × {emrp:.4f} = {cost_of_equity_adjusted:.4f}

        WACC = {w_E:.4f} × {cost_of_equity_adjusted:.4f} + {w_D:.4f} × {cost_of_debt:.4f} × (1-{marg_tax_rate:.4f})

        WACC = {w_E * cost_of_equity_adjusted:.4f} + {w_D * cost_of_debt * (1 - marg_tax_rate):.4f}

        **WACC (Adjusted) = {wacc_adjusted:.4f} or {wacc_adjusted:.2%}**

        ---

        **Original Point Estimate (β = {beta:.4f}):**

        WACC = {wacc:.4f} or {wacc:.2%}
        """)

else:
    st.info("👈 Enter your parameters in the sidebar and click 'Calculate WACC' to begin")

    # Show example
    st.markdown("### 💡 Example")
    st.markdown("""
    Try these inputs to get started:
    - **Risk-Free Rate:** 0.0415 (4.15% - check current rate at https://fred.stlouisfed.org/series/GS10)
    - **Ticker:** MSFT (Microsoft)
    - **Credit Rating:** Aaa/AAA
    - **EMRP:** 0.05 (5%)
    - **Tax Rate:** 0.25 (25%)
    """)
