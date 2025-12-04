# DCF Valuation Platform

A professional multi-page Streamlit application for complete Discounted Cash Flow (DCF) valuation of publicly traded companies.

## 🌐 Live Demo

**[Launch the App on Streamlit Cloud](https://mgt6534-dcf-nljsy2cj7pibrcjnia8dtg.streamlit.app)**

## Features

### 📊 Step 1: WACC Calculator
- Calculate Weighted Average Cost of Capital using real market data
- Beta regression against S&P 500 with 95% confidence intervals
- CAPM-based cost of equity estimation
- Credit spread lookup for cost of debt
- Interactive beta slider for sensitivity testing

### 📈 Step 2: Historical Analysis
- Analyze revenue growth trends and patterns
- Track margin evolution (Gross, EBIT, EBITDA)
- Calculate reinvestment rates and capital efficiency
- Interactive Plotly visualizations

### 💰 Step 3: DCF Valuation
- Build complete DCF model with customizable projections
- Terminal value calculation using Gordon Growth Model
- Sensitivity analysis (WACC vs Terminal Growth heatmap)
- Stock price visualization with DCF valuation bands
- Automatic investment recommendation

## 🚨 Troubleshooting

**If the app shows errors, see [TROUBLESHOOTING.md](TROUBLESHOOTING.md)!**

Most issues are caused by Yahoo Finance rate limiting. Quick fixes:
1. Upgrade yfinance: `pip install --upgrade yfinance` (requires ≥0.2.66)
2. Wait 10-15 minutes if rate limited
3. Clear Streamlit cache (menu → Clear cache)

## Running Locally

### Install Dependencies

```bash
pip install -r requirements.txt
```

### Run the App

```bash
streamlit run Home.py
```

The app opens at `http://localhost:8501`

## Project Structure

```
├── Home.py                              # Landing page (entry point)
├── pages/
│   ├── 1_📊_WACC_Calculator.py          # Step 1: WACC calculation
│   ├── 2_📈_Historical_Analysis.py      # Step 2: Historical metrics
│   └── 3_💰_DCF_Valuation.py            # Step 3: DCF model
├── .streamlit/
│   └── config.toml                      # Theme configuration
├── requirements.txt                     # Python dependencies
├── CLAUDE.md                            # Technical documentation
├── TROUBLESHOOTING.md                   # Common issues & solutions
└── README.md                            # This file
```

## Technology Stack

- **Framework:** Streamlit 1.28+
- **Data:** Yahoo Finance (yfinance 0.2.66+)
- **Analysis:** pandas, numpy, statsmodels
- **Visualization:** Plotly, Matplotlib
- **Deployment:** Streamlit Community Cloud

## Usage Tips

1. **Start with WACC Calculator** - Calculate your discount rate first
2. **Review Historical Analysis** - Understand the company's financial trends
3. **Build DCF Model** - WACC auto-populates from Step 1
4. **Test Sensitivity** - Use the heatmap to stress-test assumptions

## License

Educational and analytical purposes only. Not financial advice.
