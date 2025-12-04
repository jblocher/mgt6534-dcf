# 🚨 TROUBLESHOOTING GUIDE

## ⚠️ MOST COMMON ISSUE: Yahoo Finance Blocking

### 🔴 **CHECK THIS FIRST BEFORE DEBUGGING ANYTHING ELSE!**

If the application stops working or shows any of these errors:
- `'str' object has no attribute 'name'`
- Empty data frames / no data returned
- "Too Many Requests" errors
- "Expecting value: line 1 column 1" (JSON parsing errors)
- "possibly delisted; no price data found"
- Any error when clicking "Calculate WACC"

**The problem is almost ALWAYS Yahoo Finance blocking requests.**

---

## Quick Fix Steps (Try in Order)

### Step 1: Test if Yahoo Finance is Accessible

Run this command in your terminal:

```bash
python -c "import yfinance as yf; print(len(yf.Ticker('MSFT').history(period='1mo')))"
```

**If it returns 0 or shows errors → Yahoo is blocking you. Go to Step 2.**

**If it returns 20+ → Yahoo is working. The issue is elsewhere.**

### Step 2: Upgrade yfinance

```bash
pip install --upgrade yfinance
```

**Required minimum version: yfinance>=0.2.66**

Check your version:
```bash
pip show yfinance | grep Version
```

### Step 3: Restart Streamlit

After upgrading, restart the Streamlit server:

```bash
# Kill the running server (Ctrl+C)
# Then restart:
streamlit run Home.py
```

### Step 4: Clear Cache

In the Streamlit app:
1. Click the menu icon (top right, three horizontal lines)
2. Select "Clear cache"
3. Try your calculation again

### Step 5: Wait (If Rate Limited)

If you've been making many requests:
- Wait 10-15 minutes before trying again
- Yahoo Finance has rate limits that reset over time

---

## Why Does This Happen?

1. **Yahoo Finance actively blocks automated requests**
   - They don't want bots scraping their data
   - They update their blocking mechanisms frequently

2. **Older yfinance versions get blocked more easily**
   - yfinance 0.2.54 and below: frequently blocked
   - yfinance 0.2.66+: includes curl_cffi for better anti-blocking

3. **This is a recurring issue**
   - Has happened multiple times during development
   - Will likely happen again in the future
   - Always check this FIRST before debugging code

---

## Historical Context

**Dec 2, 2024:**
- Application was failing with `'str' object has no attribute 'name'`
- Root cause: yfinance 0.2.54 being blocked by Yahoo Finance
- Solution: Upgraded to yfinance 0.2.66
- Result: Immediately fixed

**Previous instances:**
- Similar issues have occurred multiple times
- Pattern: Yahoo updates blocking → yfinance releases fix → upgrade needed

---

## Prevention

To minimize future issues:

1. **Keep yfinance updated:**
   ```bash
   pip install --upgrade yfinance
   ```

2. **Use caching:** The app already implements caching to reduce API calls

3. **Monitor yfinance releases:** Check https://github.com/ranaroussi/yfinance/releases

4. **Test before debugging:** Always run the quick test from Step 1 above

---

## Other Issues

### Beta Slider Clears Results
- **Fixed:** Session state implementation prevents this
- If still occurring: Check that display section is outside button block

### WACC Not Auto-Populated in DCF Page
- Ensure "Calculate WACC" was clicked on Page 1
- Check `st.session_state['calculated']` is True
- Try manual WACC entry if auto-population fails

### Projection Input Errors
- Ensure comma-separated values match time horizon
- No spaces in numbers (spaces between values are OK)
- Values should be percentages (20 not 0.20)

---

## Need More Help?

1. Check `CLAUDE.md` for detailed technical documentation
2. Check `API_OPTIMIZATION.md` for API usage details
3. Review error messages in the Streamlit terminal output
4. Test individual components with Python scripts

---

## Quick Reference Commands

```bash
# Test Yahoo Finance access
python -c "import yfinance as yf; print(len(yf.Ticker('MSFT').history(period='1mo')))"

# Check yfinance version
pip show yfinance | grep Version

# Upgrade yfinance
pip install --upgrade yfinance

# Run the app
streamlit run Home.py
```

---

**Remember: When in doubt, check Yahoo Finance blocking FIRST!** 🔴
