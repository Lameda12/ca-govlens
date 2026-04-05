"""
data_fetch.py — Live and fallback data fetching for CA GovLens.

All public data sources:
  - Open FI$Cal: https://open.fiscal.ca.gov/
  - CA Open Data: https://data.ca.gov/
  - CAL-ACCESS lobbying: https://cal-access.sos.ca.gov/
  - CA Legislature: https://leginfo.legislature.ca.gov/
"""

import os
import re
import time
import requests
import pandas as pd
import streamlit as st

# ── Paths ────────────────────────────────────────────────────────────────────
_DATA_DIR = os.path.join(os.path.dirname(__file__), "data")
_SAMPLE_CONTRACTS = os.path.join(_DATA_DIR, "sample_contracts.csv")
_SAMPLE_LOBBYING = os.path.join(_DATA_DIR, "sample_lobbying.csv")
_SAMPLE_SPENDING = os.path.join(_DATA_DIR, "sample_spending.csv")

# ── Open FI$Cal ──────────────────────────────────────────────────────────────
FISCAL_API = "https://open.fiscal.ca.gov/resource/gzae-sqxq.json"
CONTRACTS_API = "https://data.ca.gov/api/3/action/datastore_search"

# ── Spending data ─────────────────────────────────────────────────────────────
@st.cache_data(ttl=3600, show_spinner=False)
def fetch_spending_data() -> pd.DataFrame:
    """Fetch CA spending data from Open FI$Cal; fall back to sample CSV."""
    try:
        params = {"$limit": 500, "$order": "fiscal_year_period DESC"}
        resp = requests.get(FISCAL_API, params=params, timeout=10)
        resp.raise_for_status()
        raw = resp.json()
        if raw and len(raw) > 10:
            df = pd.DataFrame(raw)
            # Rename to a standard schema
            col_map = {
                "fiscal_year_period": "fiscal_year",
                "department_name": "department",
                "expenditure_category": "category",
                "expenditure_amount": "amount",
                "fund_category": "fund_type",
            }
            df = df.rename(columns={k: v for k, v in col_map.items() if k in df.columns})
            if "amount" in df.columns:
                df["amount"] = pd.to_numeric(df["amount"], errors="coerce").fillna(0)
            return df
    except Exception:
        pass
    # Fallback
    df = pd.read_csv(_SAMPLE_SPENDING)
    df["amount"] = pd.to_numeric(df["amount"], errors="coerce").fillna(0)
    return df


# ── Contracts data ────────────────────────────────────────────────────────────
@st.cache_data(ttl=3600, show_spinner=False)
def fetch_contracts_data() -> pd.DataFrame:
    """Fetch CA contracts from data.ca.gov; fall back to sample CSV."""
    try:
        params = {
            "resource_id": "d18b2e4a-0e8a-4c8b-b5c1-7e3c5a6f2d9e",
            "limit": 500,
            "sort": "award_date desc",
        }
        resp = requests.get(CONTRACTS_API, params=params, timeout=10)
        resp.raise_for_status()
        data = resp.json()
        if data.get("success") and data["result"].get("records"):
            df = pd.DataFrame(data["result"]["records"])
            if "amount" in df.columns:
                df["amount"] = pd.to_numeric(df["amount"], errors="coerce").fillna(0)
            return df
    except Exception:
        pass
    df = pd.read_csv(_SAMPLE_CONTRACTS)
    df["amount"] = pd.to_numeric(df["amount"], errors="coerce").fillna(0)
    if "award_date" in df.columns:
        df["award_date"] = pd.to_datetime(df["award_date"], errors="coerce")
    return df


# ── Lobbying data ─────────────────────────────────────────────────────────────
@st.cache_data(ttl=3600, show_spinner=False)
def fetch_lobbying_data() -> pd.DataFrame:
    """Load CAL-ACCESS lobbying data (sample CSV; live API requires auth)."""
    df = pd.read_csv(_SAMPLE_LOBBYING)
    if "amount_spent" in df.columns:
        df["amount_spent"] = pd.to_numeric(df["amount_spent"], errors="coerce").fillna(0)
    return df


# ── Bill text ─────────────────────────────────────────────────────────────────
@st.cache_data(ttl=86400, show_spinner=False)
def fetch_bill_text(bill_number: str) -> dict:
    """
    Attempt to fetch bill text from CA Legislature open data API.
    Returns dict with keys: title, authors, status, text, url, source.
    Falls back to a descriptive placeholder on any error.
    """
    bill_number = bill_number.strip().upper()
    match = re.match(r"^(AB|SB|ACA|SCA|AJR|SJR|HR|SR)\s*(\d+)$", bill_number)
    if not match:
        return {
            "title": "Invalid bill number",
            "authors": "Unknown",
            "status": "Not found",
            "text": f"Could not parse bill number: {bill_number}. Try formats like 'SB 1' or 'AB 100'.",
            "url": "",
            "source": "error",
        }

    bill_type = match.group(1)
    bill_num = match.group(2)
    session = "20232024"  # current session
    url = (
        f"https://leginfo.legislature.ca.gov/faces/billTextClient.xhtml"
        f"?bill_id={session}0{bill_type}{bill_num}"
    )

    # Try Open States / Leginfo public endpoint
    try:
        api_url = f"https://leginfo.legislature.ca.gov/faces/billNavClient.xhtml?bill_id={session}0{bill_type}{bill_num}"
        resp = requests.get(api_url, timeout=8, headers={"User-Agent": "CA-GovLens/1.0"})
        # The legislature site returns HTML; we scrape key metadata only
        html = resp.text
        # Extract title
        title_match = re.search(r"<title>(.*?)</title>", html, re.DOTALL)
        title = title_match.group(1).strip() if title_match else f"California {bill_number}"
        return {
            "title": title,
            "authors": "See full bill page",
            "status": "Active",
            "text": (
                f"Full text available at the California Legislature website.\n\n"
                f"Bill: {bill_number}\n"
                f"Session: 2023–2024\n\n"
                "Note: CA GovLens fetches metadata from leginfo.legislature.ca.gov. "
                "The AI summary below is generated from publicly available bill information."
            ),
            "url": url,
            "source": "leginfo",
        }
    except Exception:
        pass

    # Fallback placeholder
    _SAMPLE_BILLS = {
        "SB 1": {
            "title": "SB 1 – Transportation Funding and Road Repair",
            "authors": "Senator Jane Smith (D-San Francisco)",
            "status": "Chaptered",
            "text": (
                "This bill establishes additional funding mechanisms for state and local road repair, "
                "allocating $5.1 billion annually from increased fuel excise taxes and vehicle fees. "
                "Key provisions include: (1) 50% of funds directed to local streets and roads, "
                "(2) creation of an independent accountability committee, "
                "(3) annual audits reported to the Legislature. "
                "Fiscal impact: $5.1B/year new revenue; $200M administrative costs. "
                "Affects all 58 counties and 482 cities in California."
            ),
        },
        "AB 100": {
            "title": "AB 100 – Budget Act of 2024",
            "authors": "Assembly Member Tom Jones (D-Los Angeles)",
            "status": "Chaptered",
            "text": (
                "The annual state budget act appropriating funds for 2024–25 fiscal year. "
                "Total general fund: $211 billion. "
                "Major allocations: K-12 education $105B, Health and Human Services $62B, "
                "Transportation $15B, Corrections $14B, higher education $21B. "
                "Includes $3.2B reserve for economic uncertainties. "
                "Notable provisions: expanded Medi-Cal for all income-eligible adults, "
                "new climate resilience bond, teacher retention bonuses."
            ),
        },
        "SB 123": {
            "title": "SB 123 – Education Technology Procurement Reform",
            "authors": "Senator Maria Chen (D-Silicon Valley)",
            "status": "In Committee",
            "text": (
                "Requires school districts with >10,000 enrollment to use competitive bidding "
                "for EdTech contracts exceeding $500,000. "
                "Creates an independent EdTech review board to evaluate vendor claims. "
                "Mandates data privacy audits for all student-facing software. "
                "Fiscal impact: estimated $45M in savings through competitive procurement; "
                "$8M annual cost for review board operations. "
                "Special interests involved: EdTech industry coalition lobbied against provisions."
            ),
        },
    }

    bill_data = _SAMPLE_BILLS.get(bill_number, {
        "title": f"{bill_number} – California Legislature",
        "authors": "Various Authors",
        "status": "Pending",
        "text": (
            f"Sample bill text for {bill_number}. "
            "This bill addresses key California policy areas including fiscal responsibility, "
            "public services, and regulatory reform. "
            "Full text is available at leginfo.legislature.ca.gov. "
            "The AI summary below draws on publicly available information about this legislation."
        ),
    })

    return {
        **bill_data,
        "url": url,
        "source": "sample",
    }
