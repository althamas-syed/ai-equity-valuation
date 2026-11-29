<div align="center">

# AI Equity Research & Valuation Engine (NSE)

**Enter an NSE ticker. Get ratios, a 5-year DCF, a sensitivity matrix, an Excel model and an AI-drafted research memo.**

[![Live App](https://img.shields.io/badge/Live%20App-Streamlit-FF4B4B?style=for-the-badge&logo=streamlit&logoColor=white)](https://ai-equity-valuation.streamlit.app/)
[![Python](https://img.shields.io/badge/Python-3.x-3776AB?style=for-the-badge&logo=python&logoColor=white)](https://www.python.org/)
[![Gemini](https://img.shields.io/badge/Gemini-2.5%20Flash-4285F4?style=for-the-badge&logo=googlegemini&logoColor=white)](https://ai.google.dev/)
[![Data](https://img.shields.io/badge/Data-Yahoo%20Finance-6001D2?style=for-the-badge&logo=yahoo&logoColor=white)](https://pypi.org/project/yfinance/)

[**Open the live app**](https://ai-equity-valuation.streamlit.app/) | [Portfolio](https://syedalthamas.me) | [Author on GitHub](https://github.com/althamas-syed)

</div>

---

## Table of contents

- [Overview](#overview)
- [Key features](#key-features)
- [How it works](#how-it-works)
- [Valuation method](#valuation-method)
- [Example run](#example-run)
- [Tech stack](#tech-stack)
- [Repository structure](#repository-structure)
- [Run locally](#run-locally)
- [Scope and limits](#scope-and-limits)
- [Roadmap](#roadmap)
- [Author](#author)

## Overview

A Streamlit app that values non-financial companies listed on the NSE. It pulls four years of financial statements through an API, calculates ratios, runs a CAPM/WACC-based 5-year DCF, shows a 5x5 sensitivity matrix, exports an Excel workbook, and drafts a 1-page equity research memo with the Gemini API.

> **Default ticker:** `TCS.NS`. Any NSE symbol with the `.NS` suffix works (for example `INFY.NS`).

## Key features

| | Feature | Detail |
| :-: | --- | --- |
| 📥 | **Automated data pull** | Income statement, balance sheet and cash flow via `yfinance`. Only fiscal years present in all three are kept. Figures are converted to INR Crores. |
| 📊 | **Ratio analysis** | Revenue growth, EBITDA margin, net margin, ROE, ROCE, debt-to-equity, cash conversion, effective tax rate. |
| 💰 | **5-year FCF DCF** | CAPM cost of equity, WACC, terminal value, intrinsic value per share against the live market price. |
| 🚦 | **Verdict** | Undervalued (price more than 10% below intrinsic value), Overvalued (more than 10% above) or Fairly Valued (within +/-10%). |
| 🎛️ | **Live assumptions** | Sidebar sliders for 5-year FCF growth, terminal growth, risk-free rate and equity risk premium. |
| 🧮 | **Sensitivity matrix** | 5x5 grid of intrinsic share price across WACC (+/-2.0% in 1.0% steps) and terminal growth (+/-1.0% in 0.5% steps). |
| 📁 | **Excel export** | Sensitivity matrix, ratios and historical financials in one `.xlsx`, generated in memory. |
| 🤖 | **AI research memo** | On-demand 1-page memo from `gemini-2.5-flash` with four sections: Executive Verdict, Financial Health, Key Risks, Valuation Conclusion. |

## How it works

```mermaid
flowchart LR
    A[NSE ticker<br/>e.g. TCS.NS] --> B[yfinance<br/>3 statements]
    B --> C[Clean to INR Cr<br/>common fiscal years]
    C --> D[Financial ratios]
    C --> E[FCF = OCF - CapEx]
    E --> F[CAPM + WACC]
    F --> G[5-yr DCF<br/>+ terminal value]
    G --> H[Intrinsic value<br/>vs market price]
    G --> I[5x5 sensitivity<br/>matrix]
    D --> J[Gemini memo]
    H --> J
    D --> K[Excel export]
    I --> K
```

Data calls are cached for one hour (`st.cache_data`).

## Valuation method

| Step | Formula |
| --- | --- |
| Free cash flow | `FCF = Operating Cash Flow - abs(Capital Expenditure)` |
| Cost of equity (CAPM) | `Ke = Rf + Beta x ERP` |
| Defaults | India 10-year G-Sec `Rf = 7.29%`, `ERP = 7.31%` |
| Beta floor | If reported beta is missing or below `0.40`, use `0.75` |
| WACC | `E/(E+D) x Ke + D/(E+D) x Kd x (1 - T)`, with `Kd = 8.50%` and `T = tax provision / pretax income` |
| Projected FCF | `FCF(t) = FCF0 x (1 + g)^t`, for `t = 1..5` |
| Terminal value | `TV = FCF5 x (1 + terminal growth) / (WACC - terminal growth)` |
| Equity value | `Enterprise value - total debt + cash` |
| Intrinsic price | `Equity value / diluted shares` |

## Example run

TCS.NS on 29 Nov 2026, default assumptions (10% FCF growth, 5% terminal growth):

| Metric | Value |
| --- | --- |
| WACC | about 12.70% |
| Intrinsic value (DCF) | about INR 2,205 per share |
| Market price | INR 2,572.50 |
| Verdict | **Overvalued** (-14.29%) |
| Sensitivity check | WACC 11.70% gives about INR 2,543, close to the market price |

> This is a model output on stated assumptions, not investment advice.

## Tech stack

| Layer | Tools |
| --- | --- |
| Language | Python |
| App framework | Streamlit |
| Data handling | pandas, NumPy |
| Market data | yfinance (Yahoo Finance) |
| Export | OpenPyXL |
| AI | Google Gemini API (`google-genai`), model `gemini-2.5-flash` |
| Deployment | Streamlit Community Cloud |

## Repository structure

```text
ai-equity-valuation/
├── app.py              # Streamlit app: data fetch, ratios, DCF, sensitivity, Excel export, AI memo
├── requirements.txt    # Python dependencies
└── README.md
```

## Run locally

```bash
git clone https://github.com/althamas-syed/ai-equity-valuation.git
cd ai-equity-valuation
pip install -r requirements.txt
export GEMINI_API_KEY="your-key"   # optional, only needed for the AI memo
streamlit run app.py
```

On Streamlit Community Cloud, set `GEMINI_API_KEY` under app Secrets. You can also paste a key into the sidebar field. Keys are not stored in the repository.

## Scope and limits

- **In scope:** asset-light and operating companies (IT services, FMCG, manufacturing, pharma), where a Free Cash Flow to the Firm DCF fits.
- **Out of scope:** banks and NBFCs. Debt is operating raw material for them, so the standard CapEx and working-capital FCF definitions do not apply.
- **Data:** comes from Yahoo Finance through `yfinance`. Line-item labels differ by company, so the code tries fallback names (for example "Total Revenue" or "Operating Revenue").
- **AI memo:** a drafting aid. The prompt injects today's date and tells the model that all supplied ratios are reported historical figures. Check the memo against the numbers shown in the app.
- **Purpose:** a learning and portfolio project, not investment advice.

## Roadmap

- [ ] Peer multiples (P/E, EV/EBITDA, P/B)
- [ ] Two-stage growth fade for mid-caps
- [ ] PDF export of the memo

## Author

**Syed Althamas** | Data Analyst

[![Portfolio](https://img.shields.io/badge/Portfolio-syedalthamas.me-0A66C2?style=flat-square)](https://syedalthamas.me)
[![LinkedIn](https://img.shields.io/badge/LinkedIn-syedalthamas-0A66C2?style=flat-square&logo=linkedin)](https://www.linkedin.com/in/syedalthamas)
[![GitHub](https://img.shields.io/badge/GitHub-althamas--syed-181717?style=flat-square&logo=github)](https://github.com/althamas-syed)
