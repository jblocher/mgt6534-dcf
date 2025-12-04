# DCF Valuation Platform - Streamlit App

A professional multi-page web application for complete Discounted Cash Flow (DCF) valuation of publicly traded companies.

## 🚨 TROUBLESHOOTING

**If the app stops working or shows errors, see [TROUBLESHOOTING.md](TROUBLESHOOTING.md) immediately!**

Most issues are caused by Yahoo Finance blocking requests. The troubleshooting guide shows how to fix this in 2 minutes.

## What This App Does

This application:
- Calculates WACC using real market data
- Uses CAPM to estimate the cost of equity
- Performs beta regression against the S&P 500
- Shows confidence intervals for your estimates
- Displays all intermediate calculations

## How to Run Locally

### Step 1: Install Required Packages

Open your terminal/command prompt and run:

```bash
pip install -r requirements.txt
```

### Step 2: Get a FRED API Key (Free!)

1. Go to https://fred.stlouisfed.org/
2. Create a free account
3. Go to "My Account" → "API Keys"
4. Generate a new API key
5. Copy it (you'll paste it into the app)

### Step 3: Run the App

In your terminal, run:

```bash
streamlit run app.py
```

The app will automatically open in your web browser at `http://localhost:8501`

### Step 4: Use the App

1. Enter your FRED API key in the sidebar
2. Choose a stock ticker (e.g., MSFT, AAPL, GOOGL)
3. Select the credit rating
4. Adjust EMRP and tax rate if needed
5. Click "Calculate WACC"

## Deploying to Vercel (Make it Public!)

Coming soon - instructions for deploying this app so anyone can access it on the web!

## Project Structure

```
.
├── app.py              # Main Streamlit application
├── requirements.txt    # Python dependencies
└── README.md          # This file
```

## Troubleshooting

**Problem:** "Module not found" error  
**Solution:** Make sure you ran `pip install -r requirements.txt`

**Problem:** "Invalid ticker symbol"  
**Solution:** Check that the ticker exists on Yahoo Finance

**Problem:** FRED API error  
**Solution:** Verify your API key is correct and active

## Next Steps

Want to extend this project? Try:
- Adding more visualization options
- Comparing multiple companies
- Integrating historical WACC trends
- Adding the full DCF model
