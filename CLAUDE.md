# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

This is a professional multi-page Streamlit web application for **complete Discounted Cash Flow (DCF) valuation** of publicly traded companies.

**Live App:** https://mgt6534-dcf-nljsy2cj7pibrcjnia8dtg.streamlit.app

**GitHub Repo:** https://github.com/jblocher/mgt6534-dcf

The application provides a three-step workflow:

1. **WACC Calculator**: Calculate Weighted Average Cost of Capital using CAPM and credit spreads
2. **Historical Analysis**: Analyze growth rates, margins, and reinvestment patterns from financial statements
3. **DCF Valuation**: Build projections and calculate intrinsic share price with sensitivity analysis

The application features:
- Real-time data from Yahoo Finance with smart caching to avoid rate limits
- Interactive Plotly visualizations for better insights
- Professional blue theme with custom CSS styling
- Session state management for persistent data across page interactions
- Comprehensive financial modeling following industry standards

## Development Commands

### Running the Application
```bash
streamlit run Home.py
```
The app runs on `http://localhost:8501` by default. The multi-page structure automatically creates navigation in the sidebar.

### Installing Dependencies
```bash
pip install -r requirements.txt
```

### Key Dependencies
- **streamlit**: Web framework (>=1.28.0)
- **yfinance**: Fetches financial data from Yahoo Finance (>=0.2.54 for better bot detection)
- **statsmodels**: OLS regression for beta calculation (>=0.14.0)
- **pandas/numpy**: Data manipulation (>=2.0.0 / >=1.24.0)
- **matplotlib**: Static visualizations (>=3.7.0)
- **plotly**: Interactive charts (>=5.17.0)

## Application Architecture

### Multi-Page Structure

The application uses Streamlit's native multi-page app feature with the following structure:

```
website/
├── Home.py                              # Landing page (entry point)
├── pages/
│   ├── 1_📊_WACC_Calculator.py          # Step 1: WACC calculation
│   ├── 2_📈_Historical_Analysis.py      # Step 2: Historical metrics
│   └── 3_💰_DCF_Valuation.py            # Step 3: DCF model
├── .streamlit/
│   └── config.toml                      # Theme configuration
├── requirements.txt
├── CLAUDE.md                            # This file
└── README.md
```

**Navigation**: Streamlit automatically creates sidebar navigation from the pages/ directory. Files are ordered by prefix (1_, 2_, 3_) and use emoji icons for visual appeal.

### Page 1: WACC Calculator (`pages/1_📊_WACC_Calculator.py`)

**Purpose**: Calculate the discount rate (WACC) used in DCF valuation.

**Key Features**:
- **Manual risk-free rate input** (avoiding FRED API rate limits)
- **Interactive beta slider** with 95% confidence interval
- **Session state persistence** for results across slider changes
- **Caching** to prevent repeated Yahoo Finance API calls
- **Retry logic** with exponential backoff for rate limit handling

**Calculation Flow**:
1. Fetch company fundamentals (market cap, total debt) - cached
2. Download 5 years of monthly returns for stock and S&P 500 - cached
3. Perform OLS regression for beta with confidence intervals
4. Calculate cost of equity: `kₑ = rf + β × EMRP`
5. Calculate cost of debt: `kd = rf + credit_spread`
6. Calculate WACC: `WACC = wₑ × kₑ + w_d × k_d × (1-t)`
7. Store all results in `st.session_state` for persistence

**Caching Implementation** (lines 84-99):
```python
@st.cache_data(ttl=3600)  # Cache for 1 hour
def get_ticker_info_cached(ticker_symbol):
    """Cached ticker fundamentals"""

@st.cache_data(ttl=3600)  # Cache for 1 hour
def download_historical_data_cached(ticker_symbol, period='5y', interval='1mo'):
    """Cached historical price data"""
```

**Session State Keys**:
- `calculated`: Boolean flag
- `ticker`, `rf`, `emrp`, `marg_tax_rate`: Input parameters
- `market_cap`, `total_debt`, `w_E`, `w_D`: Capital structure
- `beta`, `beta_upper`, `beta_lower`: Beta estimates
- `cost_of_equity`, `cost_of_debt`, `credit_spread`: Cost components
- `wacc`, `wacc_upper`, `wacc_lower`: WACC estimates
- `stock_returns`, `index_returns`, `results`: Regression data

**Interactive Features**:
- Beta slider (lines 213-221) allows real-time adjustment within confidence interval
- WACC recalculates instantly without new API calls thanks to session state
- Visualization shows regression with beta line

### Page 2: Historical Analysis (`pages/2_📈_Historical_Analysis.py`)

**Purpose**: Analyze historical financial performance to inform projections.

**Key Analyses**:
1. **Growth Rates**: Revenue and EBIT growth over time
2. **Margins**: Gross, EBIT, and EBITDA margins
3. **Reinvestment**: CapEx, D&A, Change in NWC
4. **Capital Efficiency**: NOPAT and Reinvestment Rate

**Data Sources**:
- Income statement: Revenue, EBIT, Gross Profit
- Balance sheet: Current assets/liabilities for NWC
- Cash flows: CapEx and Depreciation & Amortization

**Key Calculations**:
```python
# NWC calculation
Adj Current Assets = Current Assets - Cash
Adj Current Liabilities = Current Liabilities - Current Debt
NWC = Adj Current Assets - Adj Current Liabilities

# Reinvestment
Reinvestment = (CapEx - D&A) + Change in NWC

# NOPAT
NOPAT = EBIT × (1 - Effective Tax Rate)

# Reinvestment Rate
Reinvestment Rate = Reinvestment / NOPAT
```

**Visualizations**:
- Revenue growth trends (line + bar charts)
- Margin evolution over time (multi-line chart)
- Reinvestment components breakdown (stacked bar + line chart)
- Growth statistics tables

**Session State Keys**:
- `hist_calculated`: Boolean flag
- `hist_ticker`: Ticker symbol
- `hist_analysis_df`: Complete analysis dataframe
- `hist_income_statement`, `hist_balance_sheet`, `hist_cash_flow`: Raw statements
- `hist_scale_factor`, `hist_eff_tax_rate`: Parameters

### Page 3: DCF Valuation (`pages/3_💰_DCF_Valuation.py`)

**Purpose**: Build complete DCF model and calculate intrinsic share price.

**Workflow**:
1. **LTM Data**: Start with Last Twelve Months revenue
2. **Projections**: User inputs growth, margins, reinvestment for each year
3. **Free Cash Flow**: Calculate FCF = NOPAT × (1 - Reinvestment Rate)
4. **Present Value**: Discount FCF using WACC
5. **Terminal Value**: Gordon Growth Model
6. **Share Price**: (Firm Value - Net Debt) / Shares Outstanding

**Key Features**:
- **WACC Integration**: Automatically uses WACC from Page 1 if available
- **Flexible Projections**: Comma-separated inputs for multi-year assumptions
- **Sensitivity Analysis**: WACC vs Terminal Growth heatmap
- **Stock Price Chart**: Shows DCF valuation bands over market price
- **Investment Recommendation**: Automatically assesses over/undervaluation

**Terminal Value Calculation**:
```python
# Gordon Growth Model
TV = Last_FCF × (1 + g) / (WACC - g)

# Present Value of TV
PV_TV = TV / (1 + WACC)^n
```

**Share Price Derivation**:
```python
Firm Value = PV(FCF) + PV(Terminal Value)
Equity Value = Firm Value - Total Debt + Total Cash
Share Price = Equity Value / Shares Outstanding
```

**Visualizations**:
- Stock price with DCF valuation bands
- Revenue/FCF/Margin/Reinvestment projections (4-panel chart)
- Firm value composition pie chart
- WACC vs Terminal Growth sensitivity heatmap

**Session State Keys**:
- `dcf_calculated`: Boolean flag
- `dcf_ticker`: Ticker symbol
- `dcf_projections_df`: Complete projections dataframe
- `dcf_ltm_revenue`, `dcf_most_recent_date`: Starting point
- `dcf_shares_outstanding`: Share count
- `dcf_terminal_value`, `dcf_pv_terminal_value`: TV calculations
- `dcf_firm_value`, `dcf_equity_value`: Valuation components
- `dcf_share_price_main`, `dcf_share_price_lower`, `dcf_share_price_upper`: Price estimates
- `dcf_stock_history`: Historical prices for visualization
- `dcf_wacc_main`, `dcf_wacc_lower`, `dcf_wacc_upper`: WACC scenarios

### Home Page (`Home.py`)

**Purpose**: Professional landing page with overview and navigation guidance.

**Features**:
- Gradient header with custom CSS
- Three-step process cards with feature descriptions
- Quick start guide and tips
- Data sources and technology stack
- Professional disclaimer

**Custom Styling** (lines 12-44):
```css
.main-header: Gradient text effect
.feature-card: Card layout with left border accent
Professional color scheme matching theme
```

### Theme Configuration (`.streamlit/config.toml`)

**Color Scheme**:
- Primary: `#0066CC` (professional blue)
- Background: `#FFFFFF` (white)
- Secondary: `#F0F2F6` (light gray)
- Text: `#262730` (dark gray)

**Server Config**:
- Headless mode enabled
- Port 8501
- Usage stats disabled

## Key Implementation Details

### Caching Strategy

**Purpose**: Prevent Yahoo Finance rate limiting by caching API responses.

**Implementation**:
- `@st.cache_data(ttl=3600)` decorator caches results for 1 hour
- Separate cached functions for ticker info and historical data
- Cache automatically invalidated after 1 hour or on rate limit detection
- Dramatically reduces API calls for repeated calculations

**Benefits**:
- First calculation: Makes API calls as normal
- Subsequent calculations (same ticker, within 1 hour): Instant, no API calls
- User can change parameters (tax rate, credit rating, beta) without hitting rate limits

### Session State Management

**Purpose**: Persist calculation results across Streamlit reruns (slider changes, page navigation).

**Pattern**:
```python
# After calculation (inside button block):
st.session_state['key'] = value

# Display section (outside button block):
if st.session_state.get('key_calculated', False):
    value = st.session_state['key']
    # Display results
```

**Why It's Needed**:
- Streamlit reruns script on every interaction (slider, button, etc.)
- Without session state, calculations would disappear when moving slider
- Session state preserves data across reruns

### Error Handling

**Rate Limiting**:
- Retry logic with exponential backoff (5s, 10s, 20s delays)
- Detects 429 errors and JSON parsing errors (bot detection)
- Clear user messages explaining the issue and suggesting wait time

**Invalid Data**:
- Try-except blocks wrap all API calls
- User-friendly error messages via `st.error()` and `st.info()`
- Validation for projection input lengths (must match time horizon)

### Credit Rating to Spread Mapping

**Static Lookup Table** (lines 59-75 in WACC Calculator):
- Maps credit ratings to credit spreads based on interest coverage ratios
- Spreads range from 0.45% (Aaa/AAA) to 19.00% (D2/D)
- Function `find_spread_for_rating()` searches table by rating string

### Financial Calculations

**Beta Regression**:
- 5 years of monthly returns
- Excess returns: `return - rf/12`
- OLS regression: `stock_returns ~ constant + beta × market_returns`
- Returns beta with 95% confidence intervals

**WACC Formula**:
```
WACC = (E/(E+D)) × Cost_of_Equity + (D/(E+D)) × Cost_of_Debt × (1-Tax_Rate)

Where:
- Cost of Equity = Risk_Free_Rate + Beta × EMRP (CAPM)
- Cost of Debt = Risk_Free_Rate + Credit_Spread
```

**Free Cash Flow**:
```
Revenue × EBIT_Margin = EBIT
EBIT × (1 - Tax_Rate) = NOPAT
NOPAT × (1 - Reinvestment_Rate) = FCF
```

## Testing the Application

### Manual Testing Checklist

**Page 1 - WACC Calculator**:
1. Enter ticker (e.g., MSFT)
2. Set risk-free rate (check https://fred.stlouisfed.org/series/GS10)
3. Select appropriate credit rating
4. Click "Calculate WACC"
5. Verify beta regression plot displays
6. Test beta slider - calculations should persist
7. Recalculate with different tax rate - should be instant (cached)

**Page 2 - Historical Analysis**:
1. Enter same ticker as Page 1
2. Set effective tax rate
3. Click "Analyze Historical Data"
4. Review growth trends and margin charts
5. Check reinvestment rate patterns
6. Verify all Plotly charts are interactive

**Page 3 - DCF Valuation**:
1. Verify WACC auto-populated from Page 1
2. Enter projection assumptions (10 years default)
3. Review LTM starting point
4. Click "Build DCF Model"
5. Compare DCF price with current market price
6. Test sensitivity heatmap interactivity
7. Review valuation recommendation

### Common Test Cases

**MSFT (Microsoft)**:
- Credit Rating: Aaa/AAA
- Typical Beta: ~0.9-1.1
- Strong margins and moderate growth
- Good test case for mature company

**AAPL (Apple)**:
- Credit Rating: Aaa/AAA
- High market cap, low debt
- High margins, moderate growth
- Excellent balance sheet

**High Growth Company**:
- Use higher growth rates initially (20%+)
- Higher reinvestment rates (40%+)
- Test how DCF handles growth assumptions

### Rate Limit Testing

**If Rate Limited**:
1. Wait 10-15 minutes
2. Try different ticker
3. Verify caching by changing non-ticker parameters (should be instant)
4. Confirm cache invalidation after 1 hour

## Data Flow Between Pages

**Session State Sharing**:
- WACC Calculator → DCF Valuation: WACC estimates automatically flow
- Historical Analysis → DCF Valuation: Insights inform projection assumptions (manual)
- All pages use independent session state keys to avoid conflicts

**Typical User Workflow**:
1. Start on Home page, read overview
2. Go to WACC Calculator, calculate discount rate
3. Review Historical Analysis for context
4. Build DCF model with informed assumptions
5. Iterate: adjust assumptions, review sensitivity

## Deployment

### Live Deployment

The app is deployed on **Streamlit Community Cloud**:
- **URL:** https://mgt6534-dcf-nljsy2cj7pibrcjnia8dtg.streamlit.app
- **GitHub:** https://github.com/jblocher/mgt6534-dcf
- Auto-deploys on push to `main` branch

### Streamlit Cloud Configuration

- **Entry point:** `Home.py`
- **Branch:** `main`
- All dependencies in `requirements.txt`
- Theme configured via `.streamlit/config.toml`
- No secrets needed (risk-free rate is manual input)

### Why Streamlit Cloud (Not Vercel)

Vercel doesn't support Streamlit apps natively. Streamlit Community Cloud is free and purpose-built for Streamlit applications.

**Performance Considerations**:
- Caching reduces Yahoo Finance API load significantly
- Large projections DataFrames handled efficiently by pandas
- Plotly charts may load slower than matplotlib on weak connections
- Consider reducing cache TTL (e.g., 1800s = 30 min) for more frequent data updates

## Future Enhancements

**Potential Additions**:
- Export results to Excel/PDF
- Save/load projection scenarios
- Monte Carlo simulation for uncertainty quantification
- Comparison mode (multiple companies side-by-side)
- Historical WACC tracking over time
- Integration with real-time credit rating APIs
- Advanced sensitivity analysis (tornado charts)

## Troubleshooting

### ⚠️ MOST COMMON ISSUE: Yahoo Finance Blocking

**🔴 CHECK THIS FIRST BEFORE ANYTHING ELSE!**

If the application stops working or shows errors like:
- `'str' object has no attribute 'name'`
- Empty data frames / no data returned
- "Too Many Requests" errors
- "Expecting value: line 1 column 1" (JSON parsing errors)
- "possibly delisted; no price data found"

**The problem is almost always Yahoo Finance blocking requests.**

**Immediate Solutions (try in order):**

1. **Test if Yahoo Finance is accessible:**
   ```bash
   python -c "import yfinance as yf; print(len(yf.Ticker('MSFT').history(period='1mo')))"
   ```
   If this returns 0, Yahoo is blocking you.

2. **Upgrade yfinance to latest version:**
   ```bash
   pip install --upgrade yfinance
   ```
   **Current minimum required: yfinance>=0.2.66**

   Older versions (0.2.54 and below) are frequently blocked by Yahoo Finance.

3. **Wait 10-15 minutes if rate limited**

4. **Clear Streamlit cache:**
   - In the app UI, click the menu (top right) → "Clear cache"
   - Or restart the Streamlit server

**Why This Happens:**
- Yahoo Finance actively blocks automated requests
- They update their blocking mechanisms frequently
- Older yfinance versions lack the latest anti-blocking measures
- yfinance 0.2.66+ includes curl_cffi for better handling

**Historical Note:**
This issue has occurred multiple times during development. Always check yfinance version and Yahoo Finance accessibility first before debugging code.

---

### Other Common Issues

**"Too Many Requests" Error**:
- Yahoo Finance has rate limited your IP
- Wait 10-15 minutes before retrying
- Try different ticker (may or may not help)
- Caching should prevent repeated triggers

**"Expecting value: line 1 column 1"**:
- Another symptom of rate limiting (failed JSON parsing)
- Same solution as above

**Beta Slider Clears Results**:
- Fixed via session state implementation
- If still occurring, check that display section is outside button block

**WACC Not Auto-Populated in DCF**:
- Ensure "Calculate WACC" was clicked on Page 1
- Check `st.session_state['calculated']` is True
- Try manual WACC entry if auto-population fails

**Projection Input Errors**:
- Ensure comma-separated values match time horizon
- No spaces in numbers (spaces between values OK)
- Values should be percentages (20 not 0.20)
