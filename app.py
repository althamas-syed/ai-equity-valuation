import io
import os
from datetime import date
import numpy as np
import pandas as pd
import streamlit as st
import yfinance as yf
from google import genai

st.set_page_config(page_title="AI Equity Valuation Engine", layout="wide")
st.title("AI Equity Valuation & Financial Health Engine (NSE)")

# ---------------------------------------------------------
# 1. SIDEBAR CONTROLS
# ---------------------------------------------------------
with st.sidebar:
    st.header("Valuation Assumptions")
    ticker = st.text_input("NSE Stock Ticker", value="TCS.NS").strip().upper()
    fcf_growth = st.slider("5-Yr FCF Growth (%)", 2.0, 25.0, 10.0, 0.5) / 100
    term_growth = st.slider("Terminal Growth (%)", 2.0, 7.0, 5.0, 0.5) / 100
    rf_rate = st.slider("India Risk-Free Rate (%)", 5.0, 9.0, 7.29, 0.1) / 100
    erp = st.slider("Equity Risk Premium (%)", 4.0, 10.0, 7.31, 0.1) / 100
    api_key = st.text_input("Gemini API Key (for AI Memo)", type="password", value=os.getenv("GEMINI_API_KEY", ""))

# ---------------------------------------------------------
# 2. CACHED API DATA FETCHER
# ---------------------------------------------------------
def safe_get(df, keys):
    for k in keys:
        if k in df.index:
            return pd.to_numeric(df.loc[k], errors="coerce")
    return pd.Series(np.nan, index=df.columns, dtype="float64")

@st.cache_data(ttl=3600)
def load_stock_data(symbol):
    stock = yf.Ticker(symbol)
    inc, bal, cf, info = stock.income_stmt, stock.balance_sheet, stock.cashflow, stock.info
    dates = sorted(list(set(inc.columns) & set(bal.columns) & set(cf.columns)))
    inc, bal, cf = inc[dates], bal[dates], cf[dates]
    fy = [f"FY{d.year}" for d in dates]
    cr = 1e7

    fin = pd.DataFrame(index=fy)
    fin["Revenue_Cr"] = (safe_get(inc, ["Total Revenue", "Operating Revenue"]) / cr).values
    fin["EBITDA_Cr"] = (safe_get(inc, ["EBITDA", "Normalized EBITDA"]) / cr).values
    fin["EBIT_Cr"] = (safe_get(inc, ["EBIT", "Operating Income"]) / cr).values
    fin["Net_Income_Cr"] = (safe_get(inc, ["Net Income", "Net Income Common Stockholders"]) / cr).values
    fin["Tax_Cr"] = (safe_get(inc, ["Tax Provision"]) / cr).values
    fin["Pretax_Cr"] = (safe_get(inc, ["Pretax Income"]) / cr).values
    fin["Total_Assets_Cr"] = (safe_get(bal, ["Total Assets"]) / cr).values
    fin["Current_Assets_Cr"] = (safe_get(bal, ["Current Assets"]) / cr).values
    fin["Current_Liab_Cr"] = (safe_get(bal, ["Current Liabilities"]) / cr).values
    fin["Cash_Cr"] = (safe_get(bal, ["Cash And Cash Equivalents", "Cash Cash Equivalents And Short Term Investments"]) / cr).values
    fin["Total_Debt_Cr"] = (safe_get(bal, ["Total Debt"]) / cr).values
    fin["Equity_Cr"] = (safe_get(bal, ["Stockholders Equity", "Common Stock Equity"]) / cr).values
    fin["Operating_CF_Cr"] = (safe_get(cf, ["Operating Cash Flow", "Cash Flow From Continuing Operating Activities"]) / cr).values
    fin["CapEx_Cr"] = (safe_get(cf, ["Capital Expenditure"]).abs() / cr).values
    fin["FCF_Cr"] = fin["Operating_CF_Cr"] - fin["CapEx_Cr"]

    ratios = pd.DataFrame(index=fy)
    ratios["Revenue_Growth_%"] = fin["Revenue_Cr"].pct_change() * 100
    ratios["EBITDA_Margin_%"] = (fin["EBITDA_Cr"] / fin["Revenue_Cr"]) * 100
    ratios["Net_Margin_%"] = (fin["Net_Income_Cr"] / fin["Revenue_Cr"]) * 100
    ratios["ROE_%"] = (fin["Net_Income_Cr"] / fin["Equity_Cr"]) * 100
    ratios["ROCE_%"] = (fin["EBIT_Cr"] / (fin["Total_Assets_Cr"] - fin["Current_Liab_Cr"])) * 100
    ratios["Debt_to_Equity_x"] = fin["Total_Debt_Cr"] / fin["Equity_Cr"]
    ratios["Cash_Conversion_%"] = (fin["Operating_CF_Cr"] / fin["Net_Income_Cr"]) * 100
    ratios["Tax_Rate_%"] = (fin["Tax_Cr"] / fin["Pretax_Cr"]) * 100

    return fin.round(2), ratios.round(2), info

try:
    fin, ratios, info = load_stock_data(ticker)
except Exception as e:
    st.error(f"Could not load data for {ticker}. Check the NSE symbol (e.g., TCS.NS, INFY.NS). Error: {e}")
    st.stop()

# ---------------------------------------------------------
# 3. LIVE WACC & DCF ENGINE
# ---------------------------------------------------------
latest = fin.iloc[-1]
base_fcf = float(latest["FCF_Cr"])
debt = float(latest["Total_Debt_Cr"]) if pd.notna(latest["Total_Debt_Cr"]) else 0.0
cash = float(latest["Cash_Cr"]) if pd.notna(latest["Cash_Cr"]) else 0.0
tax_rate = float(ratios["Tax_Rate_%"].iloc[-1]) / 100

live_price = float(info["currentPrice"])
shares_cr = float(info["sharesOutstanding"]) / 1e7
mkt_cap_cr = float(info["marketCap"]) / 1e7
raw_beta = float(info.get("beta") or 0.75)
beta = raw_beta if raw_beta >= 0.4 else 0.75

cost_of_equity = rf_rate + (beta * erp)
total_cap = mkt_cap_cr + debt
wacc = (mkt_cap_cr / total_cap) * cost_of_equity + (debt / total_cap) * 0.085 * (1 - tax_rate)

def run_dcf(w, tg):
    fcfs = [base_fcf * ((1 + fcf_growth) ** yr) for yr in range(1, 6)]
    pv_fcfs = [f / ((1 + w) ** yr) for yr, f in enumerate(fcfs, 1)]
    pv_tv = (fcfs[-1] * (1 + tg) / (w - tg)) / ((1 + w) ** 5)
    eq_val = (sum(pv_fcfs) + pv_tv) - debt + cash
    return round(eq_val / shares_cr, 2)

fair_price = run_dcf(wacc, term_growth)
upside = round(((fair_price - live_price) / live_price) * 100, 2)
verdict = "Undervalued" if upside > 10 else ("Overvalued" if upside < -10 else "Fairly Valued")

# ---------------------------------------------------------
# 4. EXECUTIVE KPI CARDS & CHARTS
# ---------------------------------------------------------
st.subheader(f"{info.get('longName', ticker)} ({ticker})")
c1, c2, c3, c4 = st.columns(4)
c1.metric("Current Price", f"₹{live_price:,.2f}")
c2.metric("Intrinsic Value (DCF)", f"₹{fair_price:,.2f}", f"{upside:+.2f}%")
c3.metric("Verdict", verdict)
c4.metric("WACC (CAPM)", f"{wacc*100:.2f}%", f"Beta: {beta:.2f}")

col_left, col_right = st.columns(2)
with col_left:
    st.markdown("**Revenue vs. Free Cash Flow (₹ Cr)**")
    st.bar_chart(fin[["Revenue_Cr", "FCF_Cr"]], stack=False)
with col_right:
    st.markdown("**Profitability & Return Trends (%)**")
    st.line_chart(ratios[["EBITDA_Margin_%", "Net_Margin_%", "ROE_%", "ROCE_%"]])

# ---------------------------------------------------------
# 5. SENSITIVITY MATRIX & 1-CLICK EXCEL DOWNLOAD
# ---------------------------------------------------------
w_range = [round(wacc + d, 4) for d in [-0.02, -0.01, 0.0, 0.01, 0.02]]
tg_range = [round(term_growth + d, 4) for d in [-0.01, -0.005, 0.0, 0.005, 0.01]]
sens_df = pd.DataFrame(
    [[run_dcf(w, g) for g in tg_range] for w in w_range],
    index=[f"WACC {w*100:.2f}%" for w in w_range],
    columns=[f"Term G {g*100:.1f}%" for g in tg_range],
)

tab1, tab2, tab3 = st.tabs(["Sensitivity Matrix", "Financial Ratios", "Historical Statements (₹ Cr)"])
with tab1:
    st.dataframe(sens_df, use_container_width=True)
with tab2:
    st.dataframe(ratios.T, use_container_width=True)
with tab3:
    st.dataframe(fin[["Revenue_Cr", "EBITDA_Cr", "EBIT_Cr", "Net_Income_Cr", "Operating_CF_Cr", "FCF_Cr"]].T, use_container_width=True)

excel_buf = io.BytesIO()
with pd.ExcelWriter(excel_buf, engine="openpyxl") as writer:
    sens_df.to_excel(writer, sheet_name="Sensitivity_Matrix")
    ratios.to_excel(writer, sheet_name="Financial_Ratios")
    fin.to_excel(writer, sheet_name="Historical_Financials")

st.download_button(
    label="Download Live Excel Valuation Model (.xlsx)",
    data=excel_buf.getvalue(),
    file_name=f"{ticker.replace('.NS', '').lower()}_dcf_model.xlsx",
    mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
)

# ---------------------------------------------------------
# 6. ON-DEMAND GEMINI AI INVESTMENT MEMO
# ---------------------------------------------------------
st.divider()
st.subheader("AI Equity Research Memo (Gemini)")
if st.button("Generate AI Investment Memo"):
    if not api_key:
        st.warning("Enter your Gemini API Key in the left sidebar first.")
    else:
        with st.spinner("Analyzing financials and drafting memo..."):
            client = genai.Client(api_key=api_key)
            today_str = date.today().strftime("%B %d, %Y")
            prompt = f"""
            Today's Date: {today_str}.
            Analyst Name: Syed Althamas (do not use placeholders like [Your Analyst Name]).
            IMPORTANT: The financial ratios below are ACTUAL REPORTED historical figures, NOT projections.
            Write a crisp 1-page Equity Research Memo for {ticker} using ONLY these numbers:
            Market Price: ₹{live_price}, Intrinsic Value: ₹{fair_price} ({upside:+.2f}%), Verdict: {verdict}, WACC: {wacc*100:.2f}%.
            Ratios:\n{ratios.to_string()}
            Include 4 short sections: 1) Executive Verdict, 2) Financial Health, 3) Key Risks, 4) Valuation Conclusion.
            """
            res = client.models.generate_content(model="gemini-2.5-flash", contents=prompt)
            st.markdown(res.text)