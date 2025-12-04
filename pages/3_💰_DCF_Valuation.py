import streamlit as st
import pandas as pd
import numpy as np
import yfinance as yf
import plotly.graph_objects as go
import plotly.express as px
from plotly.subplots import make_subplots
from datetime import datetime
from curl_cffi import requests as curl_requests

# Page configuration
st.set_page_config(
    page_title="DCF Valuation",
    page_icon="💰",
    layout="wide"
)

# Title and description
st.title("💰 DCF Valuation Model")
st.markdown("""
Build a complete Discounted Cash Flow model to estimate intrinsic share price.

**Process:**
1. Start with LTM (Last Twelve Months) data
2. Input projection assumptions (growth, margins, reinvestment)
3. Calculate projected Free Cash Flows
4. Discount to present value using WACC
5. Calculate terminal value and derive share price
""")

st.divider()

# Sidebar for inputs
st.sidebar.header("⚙️ Model Inputs")

ticker = st.sidebar.text_input("Stock Ticker", value="MSFT", help="Enter a valid stock ticker symbol")
eff_tax_rate = st.sidebar.number_input("Effective Tax Rate", value=0.19, format="%.4f")

st.sidebar.markdown("---")
st.sidebar.markdown("### 📈 Projection Assumptions")

time_horizon = st.sidebar.number_input("Projection Period (Years)", value=10, min_value=5, max_value=20, step=1)

st.sidebar.markdown("**Growth Rates (%)**")
growth_input = st.sidebar.text_area(
    "Revenue Growth Rates (comma-separated)",
    value="20, 15, 15, 15, 10, 10, 10, 8, 8, 6",
    help="Enter growth rates as percentages for each year (e.g., 20, 15, 10)"
)

st.sidebar.markdown("**EBIT Margin (%)**")
ebit_margin_input = st.sidebar.text_area(
    "EBIT Margins (comma-separated)",
    value="46, 46, 46, 46, 46, 46, 46, 46, 46, 46",
    help="Enter EBIT margins as percentages for each year"
)

st.sidebar.markdown("**Reinvestment Rate (%)**")
reinv_rate_input = st.sidebar.text_area(
    "Reinvestment Rates (comma-separated)",
    value="40, 40, 30, 20, 20, 20, 20, 20, 20, 20",
    help="Enter reinvestment rates as percentages for each year"
)

st.sidebar.markdown("---")
st.sidebar.markdown("### 💰 WACC")

# Check if WACC calculated from Page 1
if st.session_state.get('calculated', False):
    wacc_from_page1 = st.session_state.get('wacc', None)
    wacc_lower_from_page1 = st.session_state.get('wacc_lower', None)
    wacc_upper_from_page1 = st.session_state.get('wacc_upper', None)

    st.sidebar.success(f"✅ WACC from Calculator: {wacc_from_page1:.2%}")
    use_calculated_wacc = st.sidebar.checkbox("Use WACC from Calculator", value=True)

    if use_calculated_wacc:
        wacc_main = wacc_from_page1
        wacc_lower = wacc_lower_from_page1
        wacc_upper = wacc_upper_from_page1
    else:
        wacc_main = st.sidebar.number_input("WACC (Main Estimate)", value=0.0872, format="%.4f")
        wacc_lower = st.sidebar.number_input("WACC (Lower CI)", value=0.0767, format="%.4f")
        wacc_upper = st.sidebar.number_input("WACC (Upper CI)", value=0.0977, format="%.4f")
else:
    st.sidebar.info("💡 Calculate WACC in the WACC Calculator page first, or enter manually below")
    wacc_main = st.sidebar.number_input("WACC (Main Estimate)", value=0.0872, format="%.4f")
    wacc_lower = st.sidebar.number_input("WACC (Lower CI)", value=0.0767, format="%.4f")
    wacc_upper = st.sidebar.number_input("WACC (Upper CI)", value=0.0977, format="%.4f")

st.sidebar.markdown("---")
st.sidebar.markdown("### 🔄 Terminal Value")
terminal_growth = st.sidebar.number_input("Terminal Growth Rate", value=0.03, format="%.4f",
                                         help="Steady-state growth rate (typically 2-4%)")

# Caching functions
def create_yfinance_session():
    """Create a curl_cffi session that impersonates Chrome's TLS fingerprint"""
    # Use curl_cffi to impersonate Chrome browser (bypasses TLS fingerprinting)
    session = curl_requests.Session(impersonate="chrome")
    return session

@st.cache_data(ttl=3600)
def get_ltm_data_cached(ticker_symbol):
    """Cached function to get LTM data and shares outstanding"""
    session = create_yfinance_session()
    ticker_obj = yf.Ticker(ticker_symbol, session=session)

    # Get quarterly financials for LTM
    quarterly_financials = ticker_obj.quarterly_financials.T.sort_index()
    ltm_data = quarterly_financials.iloc[-4:]  # Last 4 quarters

    # Get shares outstanding
    shares_outstanding = ticker_obj.info.get('sharesOutstanding', None)

    # Get current stock price and debt/cash
    info = ticker_obj.info
    current_price = info.get('currentPrice', None)
    total_debt = info.get('totalDebt', None)
    total_cash = info.get('totalCash', None)

    return {
        'ltm_data': ltm_data,
        'shares_outstanding': shares_outstanding,
        'current_price': current_price,
        'total_debt': total_debt,
        'total_cash': total_cash,
        'most_recent_date': ltm_data.index[-1]
    }

@st.cache_data(ttl=3600)
def get_stock_price_history_cached(ticker_symbol, period='1y'):
    """Cached function to get stock price history"""
    session = create_yfinance_session()
    data = yf.download(ticker_symbol, period=period, progress=False, session=session)

    # Handle MultiIndex columns from newer yfinance versions
    # yf.download() returns columns like ('Close', 'MSFT') instead of just 'Close'
    if isinstance(data.columns, pd.MultiIndex):
        # Flatten to just the price type (Close, High, Low, etc.)
        data.columns = data.columns.get_level_values(0)

    return data

# Build Model button
if st.sidebar.button("Build DCF Model", type="primary"):
    try:
        with st.spinner("Building DCF model..."):
            scale_factor = 1000000  # Display in millions

            # Parse user inputs
            growth_pattern = [float(x.strip())/100 for x in growth_input.split(',')]
            ebit_margin_pattern = [float(x.strip())/100 for x in ebit_margin_input.split(',')]
            reinv_rate_pattern = [float(x.strip())/100 for x in reinv_rate_input.split(',')]

            # Validate inputs
            if len(growth_pattern) != time_horizon:
                st.error(f"Growth rates must have {time_horizon} values (currently has {len(growth_pattern)})")
                st.stop()
            if len(ebit_margin_pattern) != time_horizon:
                st.error(f"EBIT margins must have {time_horizon} values (currently has {len(ebit_margin_pattern)})")
                st.stop()
            if len(reinv_rate_pattern) != time_horizon:
                st.error(f"Reinvestment rates must have {time_horizon} values (currently has {len(reinv_rate_pattern)})")
                st.stop()

            # Get LTM data (cached)
            ltm_info = get_ltm_data_cached(ticker)
            ltm_data = ltm_info['ltm_data']
            shares_outstanding = ltm_info['shares_outstanding'] / scale_factor
            current_price = ltm_info['current_price']
            total_debt = ltm_info['total_debt']
            total_cash = ltm_info['total_cash']
            most_recent_date = ltm_info['most_recent_date']

            # Calculate LTM revenue
            ltm_revenue = ltm_data['Total Revenue'].sum() / scale_factor

            # Create projection dates
            freq_dict = {1:'YE-JAN',2:'YE-FEB',3:'YE-MAR',4:'YE-APR', 5:'YE-MAY',6:'YE-JUN',
                        7:'YE-JUL',8:'YE-AUG', 9:'YE-SEP',10:'YE-OCT',11:'YE-NOV',12:'YE-DEC'}
            f = freq_dict[most_recent_date.month]
            projection_dates = pd.date_range(start=most_recent_date, periods=time_horizon+1, freq=f)[1:]

            # Create projections DataFrame
            projections_df = pd.DataFrame({
                'Growth': growth_pattern,
                'EBIT Margin': ebit_margin_pattern,
                'Reinvestment Rate': reinv_rate_pattern
            }, index=projection_dates)

            # Calculate projected revenue
            projected_revenue = [ltm_revenue]
            for growth_rate in projections_df['Growth']:
                projected_revenue.append(projected_revenue[-1] * (1 + growth_rate))
            projected_revenue.pop(0)

            # Calculate EBIT, NOPAT, and FCF
            projections_df['Revenue'] = projected_revenue
            projections_df['EBIT'] = projections_df['Revenue'] * projections_df['EBIT Margin']
            projections_df['NOPAT'] = projections_df['EBIT'] * (1 - eff_tax_rate)
            projections_df['FCF'] = projections_df['NOPAT'] * (1 - projections_df['Reinvestment Rate'])

            # Discount FCF to present
            present_values = []
            for i, fcf in enumerate(projections_df['FCF']):
                pv = fcf / ((1 + wacc_main) ** (i+1))
                present_values.append(pv)
            projections_df['PV of FCF'] = present_values

            # Calculate Terminal Value
            last_projected_fcf = projections_df['FCF'].iloc[-1]
            terminal_value = last_projected_fcf * (1 + terminal_growth) / (wacc_main - terminal_growth)
            pv_terminal_value = terminal_value / ((1 + wacc_main) ** time_horizon)

            # Calculate firm value and share price
            pv_fcf_sum = sum(present_values)
            firm_value = pv_fcf_sum + pv_terminal_value
            equity_value = firm_value - (total_debt / scale_factor) + (total_cash / scale_factor)
            share_price_main = equity_value / shares_outstanding

            # Calculate sensitivity with different WACC scenarios
            def calculate_share_price(wacc_rate):
                """Calculate share price for a given WACC"""
                pvs = [fcf / ((1 + wacc_rate) ** (i+1)) for i, fcf in enumerate(projections_df['FCF'])]
                tv = last_projected_fcf * (1 + terminal_growth) / (wacc_rate - terminal_growth)
                pv_tv = tv / ((1 + wacc_rate) ** time_horizon)
                fv = sum(pvs) + pv_tv
                ev = fv - (total_debt / scale_factor) + (total_cash / scale_factor)
                return ev / shares_outstanding

            share_price_lower = calculate_share_price(wacc_lower)
            share_price_upper = calculate_share_price(wacc_upper)

            # Get stock price history for visualization
            stock_history = get_stock_price_history_cached(ticker, period='1y')

            # Store in session state
            st.session_state['dcf_calculated'] = True
            st.session_state['dcf_ticker'] = ticker
            st.session_state['dcf_projections_df'] = projections_df
            st.session_state['dcf_ltm_revenue'] = ltm_revenue
            st.session_state['dcf_most_recent_date'] = most_recent_date
            st.session_state['dcf_shares_outstanding'] = shares_outstanding
            st.session_state['dcf_terminal_value'] = terminal_value
            st.session_state['dcf_pv_terminal_value'] = pv_terminal_value
            st.session_state['dcf_pv_fcf_sum'] = pv_fcf_sum
            st.session_state['dcf_firm_value'] = firm_value
            st.session_state['dcf_equity_value'] = equity_value
            st.session_state['dcf_share_price_main'] = share_price_main
            st.session_state['dcf_share_price_lower'] = share_price_lower
            st.session_state['dcf_share_price_upper'] = share_price_upper
            st.session_state['dcf_current_price'] = current_price
            st.session_state['dcf_stock_history'] = stock_history
            st.session_state['dcf_wacc_main'] = wacc_main
            st.session_state['dcf_wacc_lower'] = wacc_lower
            st.session_state['dcf_wacc_upper'] = wacc_upper
            st.session_state['dcf_terminal_growth'] = terminal_growth
            st.session_state['dcf_total_debt'] = total_debt / scale_factor
            st.session_state['dcf_total_cash'] = total_cash / scale_factor
            st.session_state['dcf_scale_factor'] = scale_factor
            st.session_state['dcf_eff_tax_rate'] = eff_tax_rate

    except Exception as e:
        st.error(f"❌ Error building DCF model: {str(e)}")
        st.info("Please check your inputs and try again.")

# Display results from session state
if st.session_state.get('dcf_calculated', False):
    ticker = st.session_state['dcf_ticker']
    projections_df = st.session_state['dcf_projections_df']
    ltm_revenue = st.session_state['dcf_ltm_revenue']
    most_recent_date = st.session_state['dcf_most_recent_date']
    shares_outstanding = st.session_state['dcf_shares_outstanding']
    terminal_value = st.session_state['dcf_terminal_value']
    pv_terminal_value = st.session_state['dcf_pv_terminal_value']
    pv_fcf_sum = st.session_state['dcf_pv_fcf_sum']
    firm_value = st.session_state['dcf_firm_value']
    equity_value = st.session_state['dcf_equity_value']
    share_price_main = st.session_state['dcf_share_price_main']
    share_price_lower = st.session_state['dcf_share_price_lower']
    share_price_upper = st.session_state['dcf_share_price_upper']
    current_price = st.session_state['dcf_current_price']
    stock_history = st.session_state['dcf_stock_history']
    wacc_main = st.session_state['dcf_wacc_main']
    wacc_lower = st.session_state['dcf_wacc_lower']
    wacc_upper = st.session_state['dcf_wacc_upper']
    terminal_growth = st.session_state['dcf_terminal_growth']
    total_debt = st.session_state['dcf_total_debt']
    total_cash = st.session_state['dcf_total_cash']
    scale_factor = st.session_state['dcf_scale_factor']
    eff_tax_rate = st.session_state['dcf_eff_tax_rate']

    st.success(f"✅ Successfully built DCF model for {ticker}")

    # Key results
    st.markdown("### 🎯 Valuation Results")

    upside_pct = ((share_price_main - current_price) / current_price) if current_price else 0
    upside_color = "normal" if abs(upside_pct) < 0.1 else "inverse"

    col1, col2, col3, col4 = st.columns(4)
    with col1:
        st.metric("DCF Share Price", f"${share_price_main:.2f}",
                 delta=f"{upside_pct:.1%} vs. market" if current_price else None,
                 delta_color=upside_color)
    with col2:
        st.metric("Current Market Price", f"${current_price:.2f}" if current_price else "N/A")
    with col3:
        st.metric("Price Range", f"${share_price_lower:.2f} - ${share_price_upper:.2f}")
    with col4:
        st.metric("Firm Value", f"${firm_value:,.2f}M")

    st.divider()

    # Visualization: Stock price with valuation bands
    st.markdown("### 📊 Stock Price vs. DCF Valuation")

    fig_stock = go.Figure()

    # Plot stock price history
    fig_stock.add_trace(go.Scatter(
        x=stock_history.index,
        y=stock_history['Close'],
        mode='lines',
        name='Market Price',
        line=dict(color='#0066CC', width=2)
    ))

    # Add DCF valuation lines
    fig_stock.add_hline(y=share_price_main, line_dash="solid", line_color="black",
                       annotation_text=f"DCF Main: ${share_price_main:.2f}",
                       annotation_position="right")

    fig_stock.add_hline(y=share_price_upper, line_dash="dash", line_color="gray",
                       annotation_text=f"Upper CI: ${share_price_upper:.2f}",
                       annotation_position="right")

    fig_stock.add_hline(y=share_price_lower, line_dash="dash", line_color="gray",
                       annotation_text=f"Lower CI: ${share_price_lower:.2f}",
                       annotation_position="right")

    # Fill confidence interval
    fig_stock.add_hrect(y0=share_price_lower, y1=share_price_upper,
                       fillcolor="gray", opacity=0.1,
                       annotation_text="DCF Range", annotation_position="left")

    fig_stock.update_layout(
        title=f'{ticker} Stock Price with DCF Valuation Estimates',
        xaxis_title='Date',
        yaxis_title='Price ($)',
        height=500,
        hovermode='x unified',
        template='plotly_white',
        showlegend=True
    )

    st.plotly_chart(fig_stock, use_container_width=True)

    # Investment recommendation
    if current_price:
        col1, col2, col3 = st.columns(3)
        with col2:
            if upside_pct > 0.2:
                st.success("🚀 **Potentially Undervalued** (>20% upside)")
            elif upside_pct > 0.1:
                st.info("📈 **Moderately Undervalued** (10-20% upside)")
            elif upside_pct > -0.1:
                st.warning("⚖️ **Fairly Valued** (±10%)")
            elif upside_pct > -0.2:
                st.warning("📉 **Moderately Overvalued** (10-20% downside)")
            else:
                st.error("⚠️ **Potentially Overvalued** (>20% downside)")

    st.divider()

    # LTM Starting Point
    st.markdown("### 📅 LTM Starting Point")
    col1, col2 = st.columns(2)
    with col1:
        st.metric("LTM Revenue", f"${ltm_revenue:,.2f}M")
        st.caption(f"Last Twelve Months ending: {most_recent_date.strftime('%Y-%m-%d')}")
    with col2:
        st.metric("Shares Outstanding", f"{shares_outstanding:,.2f}M")

    st.divider()

    # Projections Table
    st.markdown("### 📈 Financial Projections")

    display_projections = pd.DataFrame({
        'Year': range(1, len(projections_df) + 1),
        'Revenue ($M)': projections_df['Revenue'].values,
        'Growth': projections_df['Growth'].values,
        'EBIT Margin': projections_df['EBIT Margin'].values,
        'EBIT ($M)': projections_df['EBIT'].values,
        'NOPAT ($M)': projections_df['NOPAT'].values,
        'Reinv. Rate': projections_df['Reinvestment Rate'].values,
        'FCF ($M)': projections_df['FCF'].values,
        'PV of FCF ($M)': projections_df['PV of FCF'].values
    })

    st.dataframe(
        display_projections.set_index('Year').style.format({
            'Revenue ($M)': '{:,.2f}',
            'Growth': '{:.1%}',
            'EBIT Margin': '{:.1%}',
            'EBIT ($M)': '{:,.2f}',
            'NOPAT ($M)': '{:,.2f}',
            'Reinv. Rate': '{:.1%}',
            'FCF ($M)': '{:,.2f}',
            'PV of FCF ($M)': '{:,.2f}'
        }),
        use_container_width=True
    )

    # Projections visualization
    fig_proj = make_subplots(
        rows=2, cols=2,
        subplot_titles=('Revenue Projection', 'Free Cash Flow', 'EBIT Margin', 'Reinvestment Rate'),
        vertical_spacing=0.12,
        horizontal_spacing=0.10
    )

    years = list(range(1, len(projections_df) + 1))

    # Revenue
    fig_proj.add_trace(
        go.Bar(x=years, y=projections_df['Revenue'], name='Revenue',
              marker_color='#0066CC'),
        row=1, col=1
    )

    # FCF
    fig_proj.add_trace(
        go.Bar(x=years, y=projections_df['FCF'], name='FCF',
              marker_color='#00CC66'),
        row=1, col=2
    )

    # EBIT Margin
    fig_proj.add_trace(
        go.Scatter(x=years, y=projections_df['EBIT Margin']*100,
                  mode='lines+markers', name='EBIT Margin (%)',
                  line=dict(color='#CC6600', width=3)),
        row=2, col=1
    )

    # Reinvestment Rate
    fig_proj.add_trace(
        go.Scatter(x=years, y=projections_df['Reinvestment Rate']*100,
                  mode='lines+markers', name='Reinv. Rate (%)',
                  line=dict(color='#9900CC', width=3)),
        row=2, col=2
    )

    fig_proj.update_xaxes(title_text="Year", row=2, col=1)
    fig_proj.update_xaxes(title_text="Year", row=2, col=2)
    fig_proj.update_yaxes(title_text="$M", row=1, col=1)
    fig_proj.update_yaxes(title_text="$M", row=1, col=2)
    fig_proj.update_yaxes(title_text="%", row=2, col=1)
    fig_proj.update_yaxes(title_text="%", row=2, col=2)

    fig_proj.update_layout(
        height=700,
        showlegend=False,
        template='plotly_white'
    )

    st.plotly_chart(fig_proj, use_container_width=True)

    st.divider()

    # Valuation breakdown
    st.markdown("### 💰 Valuation Breakdown")

    col1, col2 = st.columns(2)

    with col1:
        st.markdown("**Present Value Components**")
        pv_components = pd.DataFrame({
            'Component': ['PV of FCF (Years 1-' + str(len(projections_df)) + ')',
                         'PV of Terminal Value',
                         'Firm Value',
                         'Less: Net Debt',
                         'Equity Value'],
            'Value ($M)': [
                f"{pv_fcf_sum:,.2f}",
                f"{pv_terminal_value:,.2f}",
                f"{firm_value:,.2f}",
                f"{(total_debt - total_cash):,.2f}",
                f"{equity_value:,.2f}"
            ]
        })
        st.dataframe(pv_components, hide_index=True, use_container_width=True)

    with col2:
        st.markdown("**Terminal Value Calculation**")
        tv_calc = pd.DataFrame({
            'Parameter': ['Last Year FCF', 'Terminal Growth', 'WACC', 'Terminal Value', 'PV of Terminal Value'],
            'Value': [
                f"${projections_df['FCF'].iloc[-1]:,.2f}M",
                f"{terminal_growth:.2%}",
                f"{wacc_main:.2%}",
                f"${terminal_value:,.2f}M",
                f"${pv_terminal_value:,.2f}M"
            ]
        })
        st.dataframe(tv_calc, hide_index=True, use_container_width=True)

    # Pie chart showing value composition
    fig_pie = go.Figure(data=[go.Pie(
        labels=['PV of FCF', 'PV of Terminal Value'],
        values=[pv_fcf_sum, pv_terminal_value],
        hole=0.4,
        marker_colors=['#0066CC', '#00CC66']
    )])
    fig_pie.update_layout(
        title='Firm Value Composition',
        height=400,
        showlegend=True
    )
    st.plotly_chart(fig_pie, use_container_width=True)

    st.divider()

    # Sensitivity analysis
    st.markdown("### 🎛️ Sensitivity Analysis: WACC Impact")

    sensitivity_data = pd.DataFrame({
        'Scenario': ['Lower CI (Optimistic)', 'Main Estimate', 'Upper CI (Conservative)'],
        'WACC': [f"{wacc_lower:.2%}", f"{wacc_main:.2%}", f"{wacc_upper:.2%}"],
        'Share Price': [f"${share_price_lower:.2f}", f"${share_price_main:.2f}", f"${share_price_upper:.2f}"],
        'vs. Current': [
            f"{((share_price_lower - current_price) / current_price):.1%}" if current_price else "N/A",
            f"{((share_price_main - current_price) / current_price):.1%}" if current_price else "N/A",
            f"{((share_price_upper - current_price) / current_price):.1%}" if current_price else "N/A"
        ]
    })

    st.dataframe(sensitivity_data, hide_index=True, use_container_width=True)

    # Sensitivity heatmap (WACC vs Terminal Growth)
    st.markdown("**WACC vs. Terminal Growth Sensitivity**")

    wacc_range = np.linspace(wacc_main - 0.02, wacc_main + 0.02, 9)
    tg_range = np.linspace(0.02, 0.05, 7)

    def calc_price(w, tg):
        """Calculate share price for given WACC and terminal growth"""
        pvs = [fcf / ((1 + w) ** (i+1)) for i, fcf in enumerate(projections_df['FCF'])]
        tv = projections_df['FCF'].iloc[-1] * (1 + tg) / (w - tg)
        pv_tv = tv / ((1 + w) ** len(projections_df))
        fv = sum(pvs) + pv_tv
        ev = fv - total_debt + total_cash
        return ev / shares_outstanding

    sensitivity_matrix = np.zeros((len(tg_range), len(wacc_range)))
    for i, tg in enumerate(tg_range):
        for j, w in enumerate(wacc_range):
            if w > tg:  # Avoid invalid calculations
                sensitivity_matrix[i, j] = calc_price(w, tg)
            else:
                sensitivity_matrix[i, j] = np.nan

    fig_heatmap = go.Figure(data=go.Heatmap(
        z=sensitivity_matrix,
        x=[f"{w:.2%}" for w in wacc_range],
        y=[f"{tg:.2%}" for tg in tg_range],
        colorscale='RdYlGn',
        text=np.round(sensitivity_matrix, 2),
        texttemplate='$%{text}',
        textfont={"size": 10},
        colorbar=dict(title="Price ($)")
    ))

    fig_heatmap.update_layout(
        title='Share Price Sensitivity (WACC vs Terminal Growth)',
        xaxis_title='WACC',
        yaxis_title='Terminal Growth Rate',
        height=500
    )

    st.plotly_chart(fig_heatmap, use_container_width=True)

    # Key assumptions summary
    with st.expander("📋 Model Assumptions Summary"):
        st.markdown(f"""
        **Company:** {ticker}

        **Projection Period:** {len(projections_df)} years

        **Growth Assumptions:**
        - Initial growth: {projections_df['Growth'].iloc[0]:.1%}
        - Final growth: {projections_df['Growth'].iloc[-1]:.1%}
        - Terminal growth: {terminal_growth:.1%}

        **Profitability:**
        - EBIT Margin: {projections_df['EBIT Margin'].iloc[0]:.1%} to {projections_df['EBIT Margin'].iloc[-1]:.1%}
        - Effective Tax Rate: {eff_tax_rate:.1%}

        **Reinvestment:**
        - Initial reinvestment rate: {projections_df['Reinvestment Rate'].iloc[0]:.1%}
        - Final reinvestment rate: {projections_df['Reinvestment Rate'].iloc[-1]:.1%}

        **Discount Rate (WACC):**
        - Main estimate: {wacc_main:.2%}
        - Range: {wacc_lower:.2%} to {wacc_upper:.2%}

        **Valuation Output:**
        - DCF Share Price: ${share_price_main:.2f}
        - 95% Confidence Interval: ${share_price_lower:.2f} to ${share_price_upper:.2f}
        - Current Market Price: ${current_price:.2f}
        - Implied Upside/(Downside): {((share_price_main - current_price) / current_price):.1%}
        """)

else:
    st.info("👈 Enter your projection assumptions in the sidebar and click 'Build DCF Model' to begin")

    st.markdown("### 💡 How to Use This DCF Model")
    st.markdown("""
    **Step 1: Understand the Inputs**
    - **Growth Rates**: How fast will revenue grow each year? Use historical analysis from Page 2 as a guide
    - **EBIT Margin**: What profitability level will the company maintain? Consider historical trends
    - **Reinvestment Rate**: How much of NOPAT needs to be reinvested? Typically decreases as company matures
    - **WACC**: Use the value calculated in Page 1, or enter manually
    - **Terminal Growth**: Long-term steady-state growth (typically 2-4%, aligned with GDP growth)

    **Step 2: Review the Output**
    - Compare DCF-implied price with current market price
    - Understand the valuation range (confidence interval)
    - Check if assumptions drive reasonable projections

    **Step 3: Sensitivity Analysis**
    - Test different WACC scenarios
    - Vary terminal growth assumptions
    - See how sensitive your valuation is to key inputs

    **Step 4: Make Investment Decision**
    - If DCF price > Market price: Potentially undervalued
    - If DCF price < Market price: Potentially overvalued
    - Always consider qualitative factors and market conditions
    """)
