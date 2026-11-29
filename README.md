# AI Equity Research & Valuation Engine (NSE)

A Streamlit app that values non-financial companies listed on the NSE. It pulls four years of financial statements through an API, calculates ratios, runs a CAPM/WACC-based 5-year DCF, shows a 5x5 sensitivity matrix, exports an Excel workbook, and drafts a 1-page equity research memo with the Gemini API.

**Live app:** https://ai-equity-valuation.streamlit.app/
**Author:** Syed Althamas ([GitHub](https://github.com/althamas-syed) | [Portfolio](https://syedalthamas.me))

## What it does

1. Takes an NSE ticker (default `TCS.NS`).
2. Fetches the income statement, balance sheet and cash flow statement via `yfinance`, keeps only fiscal years present in all three, and converts figures to INR Crores.
3. Calculates historical ratios: revenue growth, EBITDA margin, net margin, ROE, ROCE, debt-to-equity, cash conversion and effective tax rate.
4. Values the company with a 5-year Free Cash Flow DCF and terminal value, then compares intrinsic value per share with the live market price.
5. Flags the stock as Undervalued (market price more than 10% below intrinsic value), Overvalued (more than 10% above) or Fairly Valued (within +/-10%).
6. Builds a 5x5 sensitivity matrix of intrinsic share price across WACC (+/-2.0% in 1.0% steps) and terminal growth (+/-1.0% in 0.5% steps).
7. Lets you download the results as an `.xlsx` workbook, generated in memory.
8. Generates a structured 1-page research memo on demand with Gemini (`gemini-2.5-flash`).

## Method

- Free Cash Flow = Operating Cash Flow - |Capital Expenditure|
- Cost of equity (CAPM) = Rf + Beta x ERP. Defaults: India 10-year G-Sec Rf = 7.29%, ERP = 7.31%.
- If the reported beta is missing or below 0.40, a floor of 0.75 is used.
- WACC = E/(E+D) x Ke + D/(E+D) x Kd x (1 - T), with pre-tax cost of debt Kd = 8.50% and T = tax provision / pretax income.
- FCF(t) = FCF0 x (1 + g)^t for t = 1..5. Terminal value = FCF5 x (1 + terminal growth) / (WACC - terminal growth).
- Equity value = Enterprise value - total debt + cash. Intrinsic price = Equity value / diluted shares.

Sidebar sliders: 5-year FCF growth, terminal growth, risk-free rate and equity risk premium.

## Scope

Free Cash Flow to the Firm DCF suits asset-light and operating companies (IT services, FMCG, manufacturing, pharma). Banks and NBFCs are intentionally out of scope, because debt is operating raw material for them and the standard CapEx and working-capital FCF definitions do not apply.

## Example run (TCS.NS, 29 Nov 2026)

With the default assumptions (10% FCF growth, 5% terminal growth), the base case gave about 12.70% WACC, an intrinsic value of about INR 2,205 per share against a market price of INR 2,572.50, an Overvalued verdict at -14.29%. In the sensitivity matrix, a WACC of 11.70% gives about INR 2,543, close to the market price. This is a model output on stated assumptions, not investment advice.

## Tech stack

Python, Streamlit, pandas, NumPy, yfinance, OpenPyXL, Google Gemini API (`google-genai`), deployed on Streamlit Community Cloud.

## Repository

| File | Purpose |
| --- | --- |
| `app.py` | The Streamlit app: data fetch, ratios, DCF, sensitivity matrix, Excel export, AI memo |
| `requirements.txt` | Python dependencies |

Data calls are cached for one hour (`st.cache_data`).

## Run locally

```bash
git clone https://github.com/althamas-syed/ai-equity-valuation.git
cd ai-equity-valuation
pip install -r requirements.txt
export GEMINI_API_KEY="your-key"   # optional, only needed for the AI memo
streamlit run app.py
```

On Streamlit Community Cloud, set `GEMINI_API_KEY` under app Secrets. You can also paste a key into the sidebar field. Keys are not stored in the repository.

## Notes and limits

- Financial data comes from Yahoo Finance through `yfinance`. Line-item labels differ by company, so the code tries fallback names (for example "Total Revenue" or "Operating Revenue").
- The AI memo is a drafting aid. The prompt injects today's date and tells the model that all supplied ratios are reported historical figures. Check the memo against the numbers shown in the app.
- This is a learning and portfolio project, not investment advice.

## Possible next steps

Peer multiples (P/E, EV/EBITDA, P/B), a two-stage growth fade for mid-caps, and PDF export of the memo.
