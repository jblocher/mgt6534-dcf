import streamlit as st
import pandas as pd
import numpy as np
import yfinance as yf
import plotly.graph_objects as go
import plotly.express as px
from plotly.subplots import make_subplots
from curl_cffi import requests as curl_requests

# Page configuration
st.set_page_config(
    page_title="Historical Analysis",
    page_icon="📈",
    layout="wide"
)

# Title and description
st.title("📈 Historical Financial Analysis")
st.markdown("""
Analyze historical performance to inform future projections. This analysis covers:
- **Revenue & EBIT Growth** trends over time
- **Margin Analysis** (Gross, EBIT, EBITDA)
- **Reinvestment Patterns** (CapEx, D&A, NWC changes)
- **NOPAT & Reinvestment Rate** calculations
""")

st.divider()

# Sidebar for inputs
st.sidebar.header("⚙️ Input Parameters")

ticker = st.sidebar.text_input("Stock Ticker", value="MSFT", help="Enter a valid stock ticker symbol")
eff_tax_rate = st.sidebar.number_input("Effective Tax Rate", value=0.19, format="%.4f", help="Company's effective tax rate for NOPAT calculation")

# Caching functions for Yahoo Finance data
def create_yfinance_session():
    """Create a curl_cffi session that impersonates Chrome's TLS fingerprint"""
    # Use curl_cffi to impersonate Chrome browser (bypasses TLS fingerprinting)
    session = curl_requests.Session(impersonate="chrome")
    return session

@st.cache_data(ttl=3600)
def get_financial_data_cached(ticker_symbol):
    """Cached function to get all financial statements"""
    session = create_yfinance_session()
    ticker_obj = yf.Ticker(ticker_symbol, session=session)
    return {
        'income_statement': ticker_obj.financials.T.sort_index(),
        'balance_sheet': ticker_obj.balance_sheet.T.sort_index(),
        'cash_flow': ticker_obj.cashflow.T.sort_index()
    }

# Analyze button
if st.sidebar.button("Analyze Historical Data", type="primary"):
    try:
        with st.spinner("Fetching and analyzing historical data..."):
            scale_factor = 1000000  # Display in millions

            # Get financial data (cached)
            financial_data = get_financial_data_cached(ticker)
            income_statement = financial_data['income_statement'].copy()
            balance_sheet = financial_data['balance_sheet'].copy()
            cash_flow = financial_data['cash_flow'].copy()

            # ===== INCOME STATEMENT ANALYSIS =====

            # Convert to numeric
            income_statement['Gross Profit'] = pd.to_numeric(income_statement['Gross Profit'], errors='coerce')
            income_statement['Total Revenue'] = pd.to_numeric(income_statement['Total Revenue'], errors='coerce')
            income_statement['EBIT'] = pd.to_numeric(income_statement['EBIT'], errors='coerce')

            # Calculate margins
            income_statement['Gross Margin'] = income_statement['Gross Profit'] / income_statement['Total Revenue']
            income_statement['EBIT Margin'] = income_statement['EBIT'] / income_statement['Total Revenue']

            # Calculate growth rates
            income_statement['Revenue Growth'] = income_statement['Total Revenue'].pct_change()
            income_statement['EBIT Growth'] = income_statement['EBIT'].pct_change()

            # ===== BALANCE SHEET ANALYSIS =====

            # Calculate NWC
            balance_sheet['Adj Current Assets'] = balance_sheet['Current Assets'] - balance_sheet['Cash Cash Equivalents And Short Term Investments']
            balance_sheet['Adj Current Liabilities'] = balance_sheet['Current Liabilities'] - balance_sheet['Current Debt And Capital Lease Obligation']
            balance_sheet['NWC'] = balance_sheet['Adj Current Assets'] - balance_sheet['Adj Current Liabilities']
            balance_sheet['Change in NWC'] = balance_sheet['NWC'].diff()

            # ===== CASH FLOW ANALYSIS =====

            # Reverse sign of CapEx to make it positive
            cash_flow['Capital Expenditure'] = -cash_flow['Capital Expenditure']

            # Merge NWC change into cash flow
            cash_flow = cash_flow.join(balance_sheet[['Change in NWC']])

            # Calculate Reinvestment
            cash_flow['Reinvestment'] = (cash_flow['Capital Expenditure'] - cash_flow['Depreciation And Amortization']) + cash_flow['Change in NWC']

            # ===== NOPAT AND REINVESTMENT RATE =====

            # Calculate NOPAT
            income_statement['NOPAT'] = income_statement['EBIT'] * (1 - eff_tax_rate)

            # Merge for reinvestment rate calculation
            analysis_df = income_statement[['Total Revenue', 'EBIT', 'NOPAT', 'Revenue Growth', 'EBIT Growth',
                                           'Gross Margin', 'EBIT Margin']].copy()
            analysis_df = analysis_df.join(cash_flow[['Reinvestment']])
            analysis_df['Reinvestment Rate'] = analysis_df['Reinvestment'] / analysis_df['NOPAT']

            # Calculate EBITDA Margin
            ebitda_df = income_statement[['EBIT', 'Total Revenue']].join(cash_flow[['Depreciation And Amortization']])
            ebitda_df['EBITDA'] = ebitda_df['EBIT'] + ebitda_df['Depreciation And Amortization']
            ebitda_df['EBITDA Margin'] = ebitda_df['EBITDA'] / ebitda_df['Total Revenue']
            analysis_df = analysis_df.join(ebitda_df[['EBITDA Margin']])

            # Store in session state
            st.session_state['hist_calculated'] = True
            st.session_state['hist_ticker'] = ticker
            st.session_state['hist_analysis_df'] = analysis_df
            st.session_state['hist_income_statement'] = income_statement
            st.session_state['hist_balance_sheet'] = balance_sheet
            st.session_state['hist_cash_flow'] = cash_flow
            st.session_state['hist_scale_factor'] = scale_factor
            st.session_state['hist_eff_tax_rate'] = eff_tax_rate

    except Exception as e:
        st.error(f"❌ Error analyzing data: {str(e)}")
        st.info("Please check that the ticker symbol is valid and try again.")

# Display results from session state
if st.session_state.get('hist_calculated', False):
    ticker = st.session_state['hist_ticker']
    analysis_df = st.session_state['hist_analysis_df']
    income_statement = st.session_state['hist_income_statement']
    balance_sheet = st.session_state['hist_balance_sheet']
    cash_flow = st.session_state['hist_cash_flow']
    scale_factor = st.session_state['hist_scale_factor']
    eff_tax_rate = st.session_state['hist_eff_tax_rate']

    st.success(f"✅ Successfully analyzed historical data for {ticker}")

    # Key metrics summary
    st.markdown("### 📊 Key Metrics Summary")

    # Get most recent values
    latest_revenue = analysis_df['Total Revenue'].iloc[-1] / scale_factor
    latest_ebit_margin = analysis_df['EBIT Margin'].iloc[-1]
    latest_reinv_rate = analysis_df['Reinvestment Rate'].iloc[-1]
    avg_revenue_growth = analysis_df['Revenue Growth'].dropna().mean()

    col1, col2, col3, col4 = st.columns(4)
    with col1:
        st.metric("Latest Revenue", f"${latest_revenue:,.0f}M")
    with col2:
        st.metric("Avg Revenue Growth", f"{avg_revenue_growth:.2%}")
    with col3:
        st.metric("Latest EBIT Margin", f"{latest_ebit_margin:.2%}")
    with col4:
        st.metric("Latest Reinv. Rate", f"{latest_reinv_rate:.2%}")

    st.divider()

    # ===== GROWTH ANALYSIS =====
    st.markdown("### 📈 Revenue & EBIT Growth Trends")

    fig_growth = make_subplots(
        rows=2, cols=1,
        subplot_titles=('Revenue Over Time', 'Growth Rates'),
        vertical_spacing=0.12
    )

    # Revenue line chart
    fig_growth.add_trace(
        go.Scatter(
            x=analysis_df.index,
            y=analysis_df['Total Revenue'] / scale_factor,
            mode='lines+markers',
            name='Revenue ($M)',
            line=dict(color='#0066CC', width=3),
            marker=dict(size=8)
        ),
        row=1, col=1
    )

    # Growth rates
    fig_growth.add_trace(
        go.Bar(
            x=analysis_df.index,
            y=analysis_df['Revenue Growth'] * 100,
            name='Revenue Growth (%)',
            marker_color='#0066CC',
            opacity=0.7
        ),
        row=2, col=1
    )

    fig_growth.add_trace(
        go.Bar(
            x=analysis_df.index,
            y=analysis_df['EBIT Growth'] * 100,
            name='EBIT Growth (%)',
            marker_color='#00CC66',
            opacity=0.7
        ),
        row=2, col=1
    )

    fig_growth.update_xaxes(title_text="Year", row=2, col=1)
    fig_growth.update_yaxes(title_text="Revenue ($M)", row=1, col=1)
    fig_growth.update_yaxes(title_text="Growth Rate (%)", row=2, col=1)

    fig_growth.update_layout(
        height=700,
        showlegend=True,
        hovermode='x unified',
        template='plotly_white'
    )

    st.plotly_chart(fig_growth, use_container_width=True)

    # Growth statistics table
    col1, col2 = st.columns(2)
    with col1:
        growth_stats = pd.DataFrame({
            'Metric': ['Mean', 'Median', 'Std Dev', 'Min', 'Max'],
            'Revenue Growth': [
                f"{analysis_df['Revenue Growth'].mean():.2%}",
                f"{analysis_df['Revenue Growth'].median():.2%}",
                f"{analysis_df['Revenue Growth'].std():.2%}",
                f"{analysis_df['Revenue Growth'].min():.2%}",
                f"{analysis_df['Revenue Growth'].max():.2%}"
            ]
        })
        st.dataframe(growth_stats, hide_index=True, use_container_width=True)

    with col2:
        growth_stats_ebit = pd.DataFrame({
            'Metric': ['Mean', 'Median', 'Std Dev', 'Min', 'Max'],
            'EBIT Growth': [
                f"{analysis_df['EBIT Growth'].mean():.2%}",
                f"{analysis_df['EBIT Growth'].median():.2%}",
                f"{analysis_df['EBIT Growth'].std():.2%}",
                f"{analysis_df['EBIT Growth'].min():.2%}",
                f"{analysis_df['EBIT Growth'].max():.2%}"
            ]
        })
        st.dataframe(growth_stats_ebit, hide_index=True, use_container_width=True)

    st.divider()

    # ===== MARGIN ANALYSIS =====
    st.markdown("### 📊 Margin Analysis")

    fig_margins = go.Figure()

    fig_margins.add_trace(go.Scatter(
        x=analysis_df.index,
        y=analysis_df['Gross Margin'] * 100,
        mode='lines+markers',
        name='Gross Margin',
        line=dict(color='#0066CC', width=2),
        marker=dict(size=8)
    ))

    fig_margins.add_trace(go.Scatter(
        x=analysis_df.index,
        y=analysis_df['EBIT Margin'] * 100,
        mode='lines+markers',
        name='EBIT Margin',
        line=dict(color='#00CC66', width=2),
        marker=dict(size=8)
    ))

    fig_margins.add_trace(go.Scatter(
        x=analysis_df.index,
        y=analysis_df['EBITDA Margin'] * 100,
        mode='lines+markers',
        name='EBITDA Margin',
        line=dict(color='#CC6600', width=2),
        marker=dict(size=8)
    ))

    fig_margins.update_layout(
        title='Profitability Margins Over Time',
        xaxis_title='Year',
        yaxis_title='Margin (%)',
        height=500,
        hovermode='x unified',
        template='plotly_white'
    )

    st.plotly_chart(fig_margins, use_container_width=True)

    # Margin statistics
    margin_stats = pd.DataFrame({
        'Metric': ['Gross Margin', 'EBIT Margin', 'EBITDA Margin'],
        'Latest': [
            f"{analysis_df['Gross Margin'].iloc[-1]:.2%}",
            f"{analysis_df['EBIT Margin'].iloc[-1]:.2%}",
            f"{analysis_df['EBITDA Margin'].iloc[-1]:.2%}"
        ],
        'Average': [
            f"{analysis_df['Gross Margin'].mean():.2%}",
            f"{analysis_df['EBIT Margin'].mean():.2%}",
            f"{analysis_df['EBITDA Margin'].mean():.2%}"
        ],
        'Trend': [
            f"{(analysis_df['Gross Margin'].iloc[-1] - analysis_df['Gross Margin'].iloc[0]):.2%}",
            f"{(analysis_df['EBIT Margin'].iloc[-1] - analysis_df['EBIT Margin'].iloc[0]):.2%}",
            f"{(analysis_df['EBITDA Margin'].iloc[-1] - analysis_df['EBITDA Margin'].iloc[0]):.2%}"
        ]
    })
    st.dataframe(margin_stats, hide_index=True, use_container_width=True)

    st.divider()

    # ===== REINVESTMENT ANALYSIS =====
    st.markdown("### 💰 Reinvestment & NOPAT Analysis")

    fig_reinv = make_subplots(
        rows=2, cols=1,
        subplot_titles=('Reinvestment Components ($M)', 'Reinvestment Rate'),
        vertical_spacing=0.12
    )

    # Stacked bar chart for reinvestment components
    fig_reinv.add_trace(
        go.Bar(
            x=cash_flow.index,
            y=cash_flow['Capital Expenditure'] / scale_factor,
            name='CapEx',
            marker_color='#0066CC'
        ),
        row=1, col=1
    )

    fig_reinv.add_trace(
        go.Bar(
            x=cash_flow.index,
            y=-cash_flow['Depreciation And Amortization'] / scale_factor,
            name='D&A (negative)',
            marker_color='#CC6600'
        ),
        row=1, col=1
    )

    fig_reinv.add_trace(
        go.Bar(
            x=cash_flow.index,
            y=cash_flow['Change in NWC'] / scale_factor,
            name='Δ NWC',
            marker_color='#00CC66'
        ),
        row=1, col=1
    )

    # Reinvestment rate line chart
    fig_reinv.add_trace(
        go.Scatter(
            x=analysis_df.index,
            y=analysis_df['Reinvestment Rate'] * 100,
            mode='lines+markers',
            name='Reinvestment Rate (%)',
            line=dict(color='#0066CC', width=3),
            marker=dict(size=10)
        ),
        row=2, col=1
    )

    fig_reinv.update_xaxes(title_text="Year", row=2, col=1)
    fig_reinv.update_yaxes(title_text="Amount ($M)", row=1, col=1)
    fig_reinv.update_yaxes(title_text="Rate (%)", row=2, col=1)

    fig_reinv.update_layout(
        height=700,
        showlegend=True,
        hovermode='x unified',
        template='plotly_white',
        barmode='relative'
    )

    st.plotly_chart(fig_reinv, use_container_width=True)

    # Reinvestment statistics
    col1, col2 = st.columns(2)
    with col1:
        st.markdown("**Reinvestment Components ($M)**")
        reinv_components = pd.DataFrame({
            'Year': cash_flow.index.year,
            'CapEx': (cash_flow['Capital Expenditure'] / scale_factor).values,
            'D&A': (cash_flow['Depreciation And Amortization'] / scale_factor).values,
            'Δ NWC': (cash_flow['Change in NWC'] / scale_factor).values,
            'Total Reinv.': (cash_flow['Reinvestment'] / scale_factor).values
        })
        st.dataframe(reinv_components.set_index('Year').style.format("{:.2f}"), use_container_width=True)

    with col2:
        st.markdown("**NOPAT & Reinvestment Rate**")
        nopat_df = pd.DataFrame({
            'Year': analysis_df.index.year,
            'NOPAT ($M)': (analysis_df['NOPAT'] / scale_factor).values,
            'Reinv. ($M)': (analysis_df['Reinvestment'] / scale_factor).values,
            'Reinv. Rate': analysis_df['Reinvestment Rate'].values
        })
        st.dataframe(nopat_df.set_index('Year').style.format({'NOPAT ($M)': '{:.2f}',
                                                               'Reinv. ($M)': '{:.2f}',
                                                               'Reinv. Rate': '{:.2%}'}),
                    use_container_width=True)

    st.divider()

    # ===== COMPLETE DATA TABLE =====
    st.markdown("### 📋 Complete Historical Analysis")

    # Create formatted display dataframe
    display_df = pd.DataFrame({
        'Year': analysis_df.index.year,
        'Revenue ($M)': (analysis_df['Total Revenue'] / scale_factor).values,
        'Rev Growth': analysis_df['Revenue Growth'].values,
        'EBIT ($M)': (analysis_df['EBIT'] / scale_factor).values,
        'EBIT Growth': analysis_df['EBIT Growth'].values,
        'Gross Margin': analysis_df['Gross Margin'].values,
        'EBIT Margin': analysis_df['EBIT Margin'].values,
        'EBITDA Margin': analysis_df['EBITDA Margin'].values,
        'NOPAT ($M)': (analysis_df['NOPAT'] / scale_factor).values,
        'Reinv. ($M)': (analysis_df['Reinvestment'] / scale_factor).values,
        'Reinv. Rate': analysis_df['Reinvestment Rate'].values
    })

    st.dataframe(
        display_df.set_index('Year').style.format({
            'Revenue ($M)': '{:,.2f}',
            'Rev Growth': '{:.2%}',
            'EBIT ($M)': '{:,.2f}',
            'EBIT Growth': '{:.2%}',
            'Gross Margin': '{:.2%}',
            'EBIT Margin': '{:.2%}',
            'EBITDA Margin': '{:.2%}',
            'NOPAT ($M)': '{:,.2f}',
            'Reinv. ($M)': '{:,.2f}',
            'Reinv. Rate': '{:.2%}'
        }),
        use_container_width=True
    )

    # Insights section
    with st.expander("💡 Key Insights & Interpretation"):
        st.markdown(f"""
        **Growth Trajectory:**
        - Average annual revenue growth: {analysis_df['Revenue Growth'].mean():.2%}
        - EBIT is growing {'faster' if analysis_df['EBIT Growth'].mean() > analysis_df['Revenue Growth'].mean() else 'slower'} than revenue (margin {'expansion' if analysis_df['EBIT Growth'].mean() > analysis_df['Revenue Growth'].mean() else 'compression'})

        **Profitability:**
        - Current EBIT margin ({analysis_df['EBIT Margin'].iloc[-1]:.2%}) vs. historical average ({analysis_df['EBIT Margin'].mean():.2%})
        - Margin trend: {'Improving' if analysis_df['EBIT Margin'].iloc[-1] > analysis_df['EBIT Margin'].iloc[0] else 'Declining'}

        **Capital Efficiency:**
        - Average reinvestment rate: {analysis_df['Reinvestment Rate'].mean():.2%}
        - Current reinvestment rate: {analysis_df['Reinvestment Rate'].iloc[-1]:.2%}
        - {'High' if analysis_df['Reinvestment Rate'].iloc[-1] > 0.5 else 'Moderate' if analysis_df['Reinvestment Rate'].iloc[-1] > 0.3 else 'Low'} reinvestment suggests {'growth' if analysis_df['Reinvestment Rate'].iloc[-1] > 0.5 else 'mature'} phase

        **Use These Insights For:**
        1. Projection assumptions in the DCF model (next page)
        2. Understanding company's growth and margin sustainability
        3. Determining appropriate reinvestment rates for future periods
        """)

else:
    st.info("👈 Enter your parameters in the sidebar and click 'Analyze Historical Data' to begin")

    st.markdown("### 💡 What This Analysis Provides")
    st.markdown("""
    This historical analysis helps you understand:

    1. **Growth Patterns**: How fast has revenue and EBIT grown? Is it accelerating or decelerating?
    2. **Profitability Trends**: Are margins improving or compressing over time?
    3. **Reinvestment Needs**: How much is the company reinvesting to achieve its growth?
    4. **Capital Efficiency**: What's the relationship between reinvestment and NOPAT?

    These insights are crucial for making informed projections in the DCF valuation model.
    """)
