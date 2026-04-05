# 🔍 CA GovLens

> **AI that reads the data California politicians hope you won't.**

An open-source Streamlit dashboard that makes California state and local government data—bills, budgets, contracts, lobbying—instantly legible using AI. Directly inspired by Andrej Karpathy's concept of "reversing legibility."

[![Streamlit App](https://static.streamlit.io/badges/streamlit_badge_black_white.svg)](https://govlens.streamlit.app)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![Python 3.11+](https://img.shields.io/badge/python-3.11+-blue.svg)](https://www.python.org/)

---

## 🔑 Zero Cost to the Owner — Bring Your Own Key (BYOK)

**CA GovLens costs nothing to run.** There are no server-side API keys, no paid tiers, and no secrets to configure.

Users bring their own LLM API key, enter it in the sidebar once per session, and get full AI-powered analysis. Keys are stored **only in the browser session** (`st.session_state`) — never written to disk, never sent anywhere except directly to the chosen LLM provider.

### Supported Providers

| Provider | Model examples | Free tier? | Get a key |
|----------|---------------|------------|-----------|
| **Groq** (recommended) | `groq/llama3-70b-8192` | ✅ Yes | [console.groq.com](https://console.groq.com) |
| **OpenAI** | `openai/gpt-4o-mini`, `openai/gpt-4o` | ❌ Paid | [platform.openai.com](https://platform.openai.com/api-keys) |
| **Anthropic** | `anthropic/claude-3-haiku-20240307` | ❌ Paid | [console.anthropic.com](https://console.anthropic.com/settings/keys) |
| **OpenRouter** | `openrouter/openai/gpt-4o-mini` | ✅ Free credits | [openrouter.ai/keys](https://openrouter.ai/keys) |
| **DeepSeek** | `deepseek/deepseek-chat` | ✅ Very cheap | [platform.deepseek.com](https://platform.deepseek.com/api_keys) |
| **Qwen / Alibaba** | `dashscope/qwen-turbo` | ✅ Free tier | [dashscope.aliyuncs.com](https://dashscope.aliyuncs.com) |
| **Any LiteLLM model** | custom string | varies | [docs.litellm.ai/docs/providers](https://docs.litellm.ai/docs/providers) |

**Recommended for free usage:** Groq gives you fast Llama-3-70B for free. OpenRouter lets you use GPT-4o and Claude models with free starter credits. DeepSeek is extremely cheap (~$0.001/1K tokens).

### How to use Chinese models (Qwen via OpenRouter)

```
Provider: OpenRouter (100+ models)
Model: openrouter/qwen/qwen-2-7b-instruct
API Key: your OpenRouter key
```

Or use Dashscope directly:
```
Provider: Qwen / Alibaba (Dashscope)
Model: dashscope/qwen-max
API Key: your Dashscope key
```

---

## 🚀 Run Locally (One-Click)

```bash
# 1. Clone
git clone https://github.com/Lameda12/ca-govlens.git
cd ca-govlens

# 2. Install dependencies
pip install -r requirements.txt

# 3. Run (no secrets file needed!)
streamlit run app.py
```

The app works **immediately on first run** using built-in sample data. Enter any LLM API key in the sidebar ⚙️ to enable AI features.

---

## ☁️ One-Click Deploy to Streamlit Community Cloud

1. Fork this repo to your GitHub account
2. Go to [share.streamlit.io](https://share.streamlit.io) → **New app**
3. Select your fork, branch `master`, file `app.py`
4. Click **Deploy** — no secrets configuration needed
5. Share the URL — anyone can use it with their own API key

**That's it.** The app costs you $0 to host and $0 to run.

---

## ✨ Features

### 📜 Tab 1: Bill & Legislation Summarizer
- Enter any CA bill number (`SB 1`, `AB 100`, `SB 123`, etc.)
- Fetches metadata from [leginfo.legislature.ca.gov](https://leginfo.legislature.ca.gov)
- AI (via your key) summarizes in plain English:
  - What the bill actually does
  - Who pays and how much (fiscal impact)
  - Special interests and lobbying activity
  - Key changes from current law
  - How it affects everyday Californians
- Cross-references CAL-ACCESS lobbying data for the specific bill
- Optional ZIP code for local impact context
- Works without AI key (shows structured summary)

### 💰 Tab 2: Spending & Procurement Explorer
- Live data from [Open FI$Cal](https://open.fiscal.ca.gov/) and [data.ca.gov](https://data.ca.gov/)
- Interactive filters by department, contract type, minimum amount
- Rule-based anomaly detection (always on, no key needed):
  - No-bid contracts > $1M
  - Vendor concentration > 20% of total spend
  - Repeat no-bid vendors
- AI enrichment (with key): natural language risk narrative
- Charts: top vendors, competitive vs no-bid, spending by department/category/quarter
- Downloadable CSV export

### 🕸️ Tab 3: Lobbying Mapper
- Cross-references CAL-ACCESS lobbying filings with contracts awarded
- Network graph (NetworkX + Plotly): Lobbyist → Client → Agency → Bill
- Influence scoring: lobbying ROI (contracts won per lobbying dollar)
- Full searchable lobbying records table

### 🔔 Tab 4: Alerts & Dashboard Home
- Daily red-flag brief (AI-powered with key, rule-based without)
- Global search across all datasets
- Summary statistics and data overview

---

## 📂 Project Structure

```
ca-govlens/
├── app.py                    # Main Streamlit app (4 tabs + BYOK sidebar)
├── data_fetch.py             # Live API fetching with CSV fallbacks
├── analysis.py               # LiteLLM BYOK: bill summaries, anomaly detection
├── graphs.py                 # Plotly charts + NetworkX graph
├── requirements.txt
├── .streamlit/
│   ├── config.toml           # California blue theme
│   └── secrets.toml.example  # Empty — no secrets needed
├── data/
│   ├── sample_contracts.csv  # 20 realistic CA contract records
│   ├── sample_lobbying.csv   # 15 CAL-ACCESS style lobbying records
│   └── sample_spending.csv   # Dept spending by quarter
└── utils/
    ├── __init__.py
    └── helpers.py            # Currency formatting, metric cards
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

## 🛠️ Tech Stack

| Component | Technology |
|-----------|-----------|
| UI | Streamlit |
| AI (BYOK) | LiteLLM (OpenAI, Anthropic, Groq, OpenRouter, DeepSeek, Qwen…) |
| Data | pandas, DuckDB |
| Charts | Plotly Express + Graph Objects |
| Network Graphs | NetworkX + Plotly |
| HTTP | requests |
| Python | 3.11+ |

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

The BYOK model extends this philosophy: not just government transparency, but *AI transparency* — you control which model reads your data, you pay only what you use, and nothing is hidden behind a proprietary service.

> *"The goal is not to replace journalists or policy analysts. It's to give every citizen the starting point that only insiders currently have."*

---

## 🤝 Contributing

Pull requests welcome! Especially interested in:

- [ ] More CA data sources (FPPC campaign finance, CPUC filings)
- [ ] City/county level data integration
- [ ] Historical contract trend analysis
- [ ] Streaming AI responses in the bill summarizer
- [ ] Ollama support for fully local/private analysis

---

## 📄 License

MIT License — free to use, modify, and distribute.

---

*CA GovLens is a nonpartisan, open-source project. It does not endorse any political party or candidate.*
