# 🔍 CA GovLens

> **AI that reads the data California politicians hope you won't.**

An open-source Streamlit dashboard that makes California state and local government data—bills, budgets, contracts, lobbying—instantly legible using AI. Directly inspired by Andrej Karpathy's concept of "reversing legibility."

[![Streamlit App](https://static.streamlit.io/badges/streamlit_badge_black_white.svg)](https://govlens.streamlit.app)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![Python 3.11+](https://img.shields.io/badge/python-3.11+-blue.svg)](https://www.python.org/)

![CA GovLens Screenshot](https://via.placeholder.com/900x400/003865/FFFFFF?text=CA+GovLens+Dashboard)

---

## 🚀 Run Locally (One-Click)

```bash
# 1. Clone
git clone https://github.com/Lameda12/ca-govlens.git
cd ca-govlens

# 2. Install dependencies
pip install -r requirements.txt

# 3. Add your Groq API key (optional but recommended for AI features)
cp .streamlit/secrets.toml.example .streamlit/secrets.toml
# Edit .streamlit/secrets.toml and add your GROQ_API_KEY

# 4. Run
streamlit run app.py
```

The app works **immediately on first run** using built-in sample data. Live API calls to Open FI$Cal and data.ca.gov are attempted automatically; sample data is used as fallback if they're unavailable.

---

## 🔑 Getting a Groq API Key (Free)

Groq provides free API access to Llama-3-70B for fast, high-quality AI analysis:

1. Go to [console.groq.com](https://console.groq.com)
2. Sign up for a free account
3. Click **API Keys** → **Create API Key**
4. Copy the key (starts with `gsk_...`)
5. Paste it in `.streamlit/secrets.toml`:

```toml
GROQ_API_KEY = "gsk_your_key_here"
```

Without a key, CA GovLens still works — you get structured rule-based summaries instead of AI-powered analysis.

---

## ✨ Features

### 📜 Tab 1: Bill & Legislation Summarizer
- Enter any CA bill number (e.g. `SB 1`, `AB 100`, `SB 123`)
- Fetches metadata from [leginfo.legislature.ca.gov](https://leginfo.legislature.ca.gov)
- AI summarizes in plain English:
  - What the bill actually does
  - Who pays and how much
  - Special interests and lobbying activity
  - Key changes from current law
  - How it affects everyday Californians
- Cross-references CAL-ACCESS lobbying data for the specific bill
- Optional ZIP code context for local impact

### 💰 Tab 2: Spending & Procurement Explorer
- Live data from [Open FI$Cal](https://open.fiscal.ca.gov/) and [data.ca.gov](https://data.ca.gov/)
- Interactive filters by department, contract type, and minimum amount
- AI anomaly detection flags:
  - No-bid contracts above $1M
  - Vendor concentration (>20% of total spend)
  - Repeat no-bid vendors
- Charts: top vendors, competitive vs no-bid breakdown, spending by department/category/quarter
- Full downloadable contract dataset (CSV)

### 🕸️ Tab 3: Lobbying Mapper
- Cross-references CAL-ACCESS lobbying filings with contracts awarded
- Network graph (NetworkX + Plotly) showing: Lobbyist → Client → Agency → Bill
- Influence scoring: who spent the most lobbying and what contracts did they win?
- ROI ratio: contracts won per lobbying dollar spent
- Full searchable lobbying records table

### 🔔 Tab 4: Alerts & Dashboard Home
- AI-generated daily red-flag brief (3 bullets, 30-second read)
- Global search across all datasets (contracts, lobbying, spending)
- Summary statistics and data overview
- About section with data source links

---

## 📂 Project Structure

```
ca-govlens/
├── app.py                    # Main Streamlit app (4 tabs)
├── data_fetch.py             # Live API fetching with sample fallbacks
├── analysis.py               # Groq AI: bill summaries, anomaly detection
├── graphs.py                 # Plotly charts + NetworkX graph
├── requirements.txt
├── .streamlit/
│   ├── config.toml           # California blue theme
│   └── secrets.toml.example  # API key template
├── data/
│   ├── sample_contracts.csv  # 20 realistic CA contract records
│   ├── sample_lobbying.csv   # 15 CAL-ACCESS style lobbying records
│   └── sample_spending.csv   # Dept spending by quarter
└── utils/
    ├── __init__.py
    └── helpers.py            # Currency formatting, color palette, metric cards
```

---

## 🗂️ Data Sources

| Source | Data | URL |
|--------|------|-----|
| Open FI$Cal | State expenditures | [open.fiscal.ca.gov](https://open.fiscal.ca.gov/) |
| CA Open Data Portal | Contracts & procurement | [data.ca.gov](https://data.ca.gov/) |
| CAL-ACCESS | Lobbying filings | [cal-access.sos.ca.gov](https://cal-access.sos.ca.gov/) |
| CA Legislature | Bill text & status | [leginfo.legislature.ca.gov](https://leginfo.legislature.ca.gov/) |

All data sources are **100% public** — no scraping, no proprietary APIs.

---

## 🧠 How This Reverses Government Legibility

Andrej Karpathy wrote about how AI can reverse the "legibility barrier" — the gap between data that is *technically public* and data that is *practically understandable*.

California publishes enormous amounts of government data. But:

- Budget documents are thousands of pages of tables
- Contract databases require knowing the right queries
- Lobbying filings are spread across dozens of PDFs
- Bills are written in dense legal language with cross-references to dozens of prior statutes

**CA GovLens closes this gap** by:

1. **Fetching** public data automatically from official state APIs
2. **Detecting** anomalies that would take a policy analyst days to find manually
3. **Summarizing** bills in plain English a high-schooler can understand
4. **Connecting** lobbying money to contracts won in a visual network graph
5. **Briefing** residents daily on what their government spent and who benefited

The goal isn't to make government look bad — it's to make government *legible*. An informed electorate is the best accountability mechanism.

> *"The goal is not to replace journalists or policy analysts. It's to give every citizen the starting point that only insiders currently have."*

---

## 🛠️ Tech Stack

| Component | Technology |
|-----------|-----------|
| UI | Streamlit |
| AI | Groq API (Llama-3-70B) |
| Data | pandas, DuckDB |
| Charts | Plotly Express + Graph Objects |
| Network Graphs | NetworkX + Plotly |
| HTTP | requests |
| Python | 3.11+ |

---

## 🤝 Contributing

Pull requests welcome! Especially interested in:

- [ ] More CA data sources (FPPC campaign finance, court records, CPUC filings)
- [ ] City/county level data integration
- [ ] Historical contract trend analysis
- [ ] Email/SMS alert subscriptions
- [ ] Better bill text extraction from leginfo

```bash
# Development setup
git clone https://github.com/Lameda12/ca-govlens.git
cd ca-govlens
pip install -r requirements.txt
streamlit run app.py
```

---

## 📄 License

MIT License — free to use, modify, and distribute.

---

## ⭐ Acknowledgments

- Inspired by Andrej Karpathy's writing on AI and legibility
- Data provided by California state agencies under open data policies
- Built with [Streamlit](https://streamlit.io), [Groq](https://groq.com), and [Plotly](https://plotly.com)

---

*CA GovLens is a nonpartisan, open-source project. It does not endorse any political party or candidate.*
