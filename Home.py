import streamlit as st

# Page configuration
st.set_page_config(
    page_title="DCF Valuation Platform",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS for professional styling
st.markdown("""
<style>
    .main-header {
        font-size: 3rem;
        font-weight: 700;
        background: linear-gradient(90deg, #0066CC 0%, #004C99 100%);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        margin-bottom: 1rem;
    }
    .subtitle {
        font-size: 1.2rem;
        color: #666;
        margin-bottom: 2rem;
    }
    .feature-card {
        background: #F8F9FA;
        border-radius: 10px;
        padding: 1.5rem;
        margin: 1rem 0;
        border-left: 4px solid #0066CC;
    }
    .feature-title {
        font-size: 1.3rem;
        font-weight: 600;
        color: #262730;
        margin-bottom: 0.5rem;
    }
    .feature-description {
        color: #666;
        line-height: 1.6;
    }
</style>
""", unsafe_allow_html=True)

# Header
st.markdown('<h1 class="main-header">DCF Valuation Platform</h1>', unsafe_allow_html=True)
st.markdown('<p class="subtitle">Professional Discounted Cash Flow Analysis & Company Valuation</p>', unsafe_allow_html=True)

st.divider()

# Introduction
col1, col2 = st.columns([2, 1])

with col1:
    st.markdown("### Welcome to the DCF Valuation Platform")
    st.markdown("""
    This application provides a comprehensive framework for performing Discounted Cash Flow (DCF)
    analysis on publicly traded companies. Built for finance professionals, analysts, and students,
    our platform guides you through the complete valuation process from WACC calculation to final
    share price estimation.
    """)

    st.markdown("#### 🎯 Key Features")
    st.markdown("""
    - **Real-time market data** integration via Yahoo Finance
    - **Interactive visualizations** for better insights
    - **Confidence intervals** for risk-adjusted valuations
    - **Professional-grade analysis** following industry standards
    """)

with col2:
    st.info("👈 **Get Started:** Select a page from the sidebar to begin your analysis")

st.divider()

# Three-Step Process
st.markdown("### 📋 Three-Step Valuation Process")

col1, col2, col3 = st.columns(3)

with col1:
    st.markdown("""
    <div class="feature-card">
        <div class="feature-title">📊 Step 1: WACC Calculator</div>
        <div class="feature-description">
            Calculate the Weighted Average Cost of Capital using:
            <ul>
                <li>CAPM for cost of equity</li>
                <li>Beta regression analysis</li>
                <li>Credit spread adjustments</li>
                <li>Interactive beta sensitivity</li>
            </ul>
        </div>
    </div>
    """, unsafe_allow_html=True)

with col2:
    st.markdown("""
    <div class="feature-card">
        <div class="feature-title">📈 Step 2: Historical Analysis</div>
        <div class="feature-description">
            Analyze historical performance:
            <ul>
                <li>Revenue & EBIT growth trends</li>
                <li>Margin analysis over time</li>
                <li>Reinvestment patterns</li>
                <li>NOPAT & FCF calculations</li>
            </ul>
        </div>
    </div>
    """, unsafe_allow_html=True)

with col3:
    st.markdown("""
    <div class="feature-card">
        <div class="feature-title">💰 Step 3: DCF Valuation</div>
        <div class="feature-description">
            Build your DCF model:
            <ul>
                <li>Project future cash flows</li>
                <li>Terminal value estimation</li>
                <li>Share price calculation</li>
                <li>Sensitivity analysis</li>
            </ul>
        </div>
    </div>
    """, unsafe_allow_html=True)

st.divider()

# Quick Start Guide
st.markdown("### 🚀 Quick Start Guide")

with st.expander("📖 How to Use This Application"):
    st.markdown("""
    **1. Enter Company Information**
    - Navigate to the WACC Calculator page
    - Enter the ticker symbol (e.g., MSFT, AAPL, GOOGL)
    - Input the current risk-free rate
    - Select credit rating and other parameters

    **2. Calculate WACC**
    - Click "Calculate WACC" to fetch real-time data
    - Review the beta regression results
    - Use the interactive slider to explore different beta scenarios
    - Note the WACC range for sensitivity analysis

    **3. Analyze Historical Performance**
    - Go to the Historical Analysis page
    - Review growth rates, margins, and reinvestment patterns
    - Understand the company's financial trends
    - Use insights to inform your projections

    **4. Build DCF Model**
    - Navigate to the DCF Valuation page
    - Input your projection assumptions
    - Review the calculated share price
    - Perform sensitivity analysis with different WACC scenarios

    **5. Make Investment Decision**
    - Compare DCF-implied price with current market price
    - Consider the confidence intervals
    - Factor in qualitative analysis
    - Make an informed investment decision
    """)

with st.expander("💡 Tips for Best Results"):
    st.markdown("""
    - **Data Quality**: Ensure you're using the most recent risk-free rate from FRED
    - **Credit Rating**: Select the appropriate credit rating for accurate cost of debt
    - **Growth Assumptions**: Base projections on historical trends and industry outlook
    - **Terminal Growth**: Use conservative steady-state growth rates (2-4%)
    - **Sensitivity Analysis**: Always consider a range of outcomes, not just point estimates
    - **Market Context**: Compare your valuation with peer companies and market multiples
    """)

st.divider()

# Footer
col1, col2, col3 = st.columns(3)

with col1:
    st.markdown("#### 📚 Data Sources")
    st.markdown("""
    - Yahoo Finance (yfinance)
    - FRED API (Optional)
    - Real-time market data
    """)

with col2:
    st.markdown("#### ⚙️ Technologies")
    st.markdown("""
    - Python & Streamlit
    - Pandas & NumPy
    - Plotly Visualizations
    """)

with col3:
    st.markdown("#### 📞 Support")
    st.markdown("""
    - Interactive tooltips
    - Example calculations
    - Comprehensive error handling
    """)

st.divider()

# Disclaimer
st.caption("""
**Disclaimer:** This tool is for educational and analytical purposes only.
DCF valuations involve assumptions and estimates that may not reflect actual future outcomes.
Always conduct comprehensive due diligence before making investment decisions.
""")
