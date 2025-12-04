import streamlit as st
import pandas as pd
import numpy as np
import yfinance as yf
import statsmodels.api as sm
import matplotlib.pyplot as plt
import fredapi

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
- Company fundamentals & stock prices: Yahoo Finance
- S&P 500 Index: FRED (Federal Reserve Economic Data)
- Risk-free rate: Manual input (to avoid rate limits)
""")

st.divider()

# Sidebar for inputs
st.sidebar.header("⚙️ Input Parameters")

# Get FRED API key from user
fred_api_key = st.sidebar.text_input(
    "FRED API Key", 
    type="password",
    help="Get your free API key from https://fred.stlouisfed.org/docs/api/api_key.html"
)

# Manual risk-free rate input (to avoid FRED rate limits)
rf_manual = st.sidebar.number_input(
    "Risk-Free Rate (10-year Treasury)", 
    value=0.0415, 
    format="%.4f",
    help="Current 10-year Treasury yield as a decimal (e.g., 0.0415 for 4.15%)"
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

# Calculate button
if st.sidebar.button("Calculate WACC", type="primary"):
    if not fred_api_key:
        st.error("⚠️ Please enter your FRED API key in the sidebar")
    else:
        try:
            with st.spinner("Calculating WACC..."):
                # Use manual risk-free rate to avoid FRED rate limits
                rf = rf_manual
                
                # OPTIMIZED: Single call to Yahoo Finance for all company data
                ticker_obj = yf.Ticker(ticker)
                scale_factor = 1000000
                
                # Get company fundamentals from info
                market_cap = ticker_obj.info['marketCap']/scale_factor
                total_debt = ticker_obj.info['totalDebt']/scale_factor
                
                # Get 5 years of monthly stock data from the SAME ticker object
                stock_data = ticker_obj.history(period="5y", interval="1mo")
                
                # Calculate weights
                w_E = market_cap / (market_cap + total_debt)
                w_D = 1 - w_E
                
                # Get S&P 500 data from FRED (single call)
                fred = fredapi.Fred(api_key=fred_api_key)
                sp500_data = fred.get_series('SP500')
                
                # Align dates: convert both to monthly period and merge
                stock_data.index = pd.to_datetime(stock_data.index).to_period('M')
                sp500_series = pd.Series(sp500_data.values, index=pd.to_datetime(sp500_data.index).to_period('M'))
                
                # Create a dataframe with both aligned
                aligned_data = pd.DataFrame({
                    'stock_close': stock_data['Close'],
                    'sp500': sp500_series
                }).dropna()
                
                # Calculate returns (excess returns over risk-free rate)
                stock_returns = aligned_data['stock_close'].pct_change().dropna() - rf/12
                index_returns = aligned_data['sp500'].pct_change().dropna() - rf/12
                
                # Align the returns (they should already be aligned, but just to be safe)
                common_index = stock_returns.index.intersection(index_returns.index)
                stock_returns = stock_returns[common_index]
                index_returns = index_returns[common_index]
                
                # Run OLS regression for beta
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
                
                # Display results
                st.success(f"✅ Successfully calculated WACC for {ticker}")
                
                # Key metrics at the top
                col1, col2, col3 = st.columns(3)
                with col1:
                    st.metric("WACC", f"{wacc:.2%}")
                with col2:
                    st.metric("Lower CI (95%)", f"{wacc_lower:.2%}")
                with col3:
                    st.metric("Upper CI (95%)", f"{wacc_upper:.2%}")
                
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
                        'Component': ['Risk-Free Rate', 'Beta', 'EMRP', 'Cost of Equity', 'Credit Spread', 'Cost of Debt'],
                        'Value': [f"{rf:.2%}", f"{beta:.4f}", f"{emrp:.2%}", f"{cost_of_equity:.2%}", f"{credit_spread:.2%}", f"{cost_of_debt:.2%}"]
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
                st.markdown("### 📊 WACC Confidence Intervals")
                wacc_df = pd.DataFrame({
                    'Estimate': ['Lower CI (95%)', 'WACC', 'Upper CI (95%)'],
                    'Value': [f"{wacc_lower:.2%}", f"{wacc:.2%}", f"{wacc_upper:.2%}"]
                })
                st.dataframe(wacc_df, hide_index=True, use_container_width=True)
                
                # Formula breakdown
                with st.expander("🔍 See WACC Calculation Details"):
                    st.markdown(f"""
                    **WACC Calculation:**
                    
                    WACC = wₑ × kₑ + w_d × k_d × (1-t)
                    
                    WACC = {w_E:.4f} × {cost_of_equity:.4f} + {w_D:.4f} × {cost_of_debt:.4f} × (1-{marg_tax_rate:.4f})
                    
                    WACC = {w_E * cost_of_equity:.4f} + {w_D * cost_of_debt * (1 - marg_tax_rate):.4f}
                    
                    **WACC = {wacc:.4f} or {wacc:.2%}**
                    """)
                
        except Exception as e:
            st.error(f"❌ Error calculating WACC: {str(e)}")
            st.info("Please check that the ticker symbol is valid and try again.")

else:
    st.info("👈 Enter your parameters in the sidebar and click 'Calculate WACC' to begin")
    
    # Show example
    st.markdown("### 💡 Example")
    st.markdown("""
    Try these inputs to get started:
    - **Ticker:** MSFT (Microsoft)
    - **Credit Rating:** Aaa/AAA
    - **EMRP:** 0.05 (5%)
    - **Tax Rate:** 0.25 (25%)
    
    Don't forget to add your FRED API key! Get one free at: https://fred.stlouisfed.org/docs/api/api_key.html
    """)
