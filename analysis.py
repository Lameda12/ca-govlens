"""
analysis.py — AI-powered analysis using Groq (Llama-3-70B).

Provides:
  - Bill summarization in plain English
  - Contract anomaly detection
  - Lobbying influence scoring
  - Daily red-flag summary
"""

import streamlit as st

try:
    from groq import Groq
    _GROQ_AVAILABLE = True
except ImportError:
    _GROQ_AVAILABLE = False


def _get_groq_client():
    """Return a Groq client using the API key from st.secrets."""
    if not _GROQ_AVAILABLE:
        return None
    try:
        api_key = st.secrets.get("GROQ_API_KEY", "")
        if not api_key or api_key.startswith("gsk_xxx"):
            return None
        return Groq(api_key=api_key)
    except Exception:
        return None


def _groq_complete(prompt: str, system: str = "", max_tokens: int = 1024) -> str:
    """Call Groq Llama-3-70B and return the response text."""
    client = _get_groq_client()
    if client is None:
        return None
    messages = []
    if system:
        messages.append({"role": "system", "content": system})
    messages.append({"role": "user", "content": prompt})
    try:
        resp = client.chat.completions.create(
            model="llama3-70b-8192",
            messages=messages,
            max_tokens=max_tokens,
            temperature=0.3,
        )
        return resp.choices[0].message.content.strip()
    except Exception as e:
        return f"[Groq error: {e}]"


# ── Bill Summarizer ───────────────────────────────────────────────────────────

def summarize_bill(bill_number: str, bill_data: dict, zip_code: str = "") -> dict:
    """
    Summarize a CA bill using Groq AI.
    Returns dict with: plain_english, costs, special_interests, changes, local_impact.
    Falls back to rule-based summary if Groq is unavailable.
    """
    system = (
        "You are a nonpartisan California policy analyst who explains government bills "
        "in plain English for everyday residents. Be concise, factual, and highlight "
        "what matters most to regular Californians. Avoid jargon."
    )

    zip_context = f"\nAlso note any specific impacts relevant to zip code {zip_code}." if zip_code else ""

    prompt = f"""Analyze this California bill and provide a structured summary:

Bill Number: {bill_number}
Title: {bill_data.get('title', 'Unknown')}
Status: {bill_data.get('status', 'Unknown')}
Authors: {bill_data.get('authors', 'Unknown')}

Bill Text/Description:
{bill_data.get('text', 'No text available')}
{zip_context}

Provide your analysis in EXACTLY this format (use these headers):

## Plain English Summary
[2-3 sentences anyone can understand]

## Who Pays and How Much
[Costs to taxpayers, beneficiaries, fiscal impact]

## Special Interests & Lobbying
[Industries or groups that lobbied for/against this bill]

## Key Changes from Current Law
[What specifically changes if this passes]

## How This Affects Everyday Californians
[Concrete impact on residents, workers, families]
"""

    ai_result = _groq_complete(prompt, system=system, max_tokens=1200)

    if ai_result and not ai_result.startswith("[Groq error"):
        return {"ai_summary": ai_result, "source": "groq"}

    # Rule-based fallback
    title = bill_data.get("title", bill_number)
    text = bill_data.get("text", "")
    return {
        "ai_summary": f"""## Plain English Summary
{title}. {text[:300]}...

## Who Pays and How Much
Fiscal impact information is available in the bill's full text at leginfo.legislature.ca.gov.

## Special Interests & Lobbying
Review CAL-ACCESS lobbying records for filings related to {bill_number}.

## Key Changes from Current Law
See the bill's chaptering notes or committee analysis for specific statutory changes.

## How This Affects Everyday Californians
This legislation affects California residents through changes in state policy and funding priorities.

---
*Add your GROQ_API_KEY to .streamlit/secrets.toml for AI-powered analysis.*
""",
        "source": "fallback",
    }


# ── Contract Anomaly Detection ────────────────────────────────────────────────

def detect_contract_anomalies(df) -> list[dict]:
    """
    Flag suspicious contract patterns:
    - No-bid contracts > $1M
    - Repeated vendor concentration (>30% of total spend)
    - Single vendor spikes
    Returns list of anomaly dicts with {type, description, severity, vendor, amount}.
    """
    anomalies = []
    if df is None or df.empty:
        return anomalies

    # 1. No-bid contracts above threshold
    if "type" in df.columns and "amount" in df.columns:
        no_bid = df[
            (df["type"].str.contains("No-Bid", case=False, na=False)) &
            (df["amount"] > 1_000_000)
        ]
        for _, row in no_bid.iterrows():
            anomalies.append({
                "type": "No-Bid Contract",
                "description": f"{row.get('vendor','Unknown')} received ${row['amount']:,.0f} without competitive bidding",
                "severity": "HIGH" if row["amount"] > 10_000_000 else "MEDIUM",
                "vendor": row.get("vendor", "Unknown"),
                "amount": row["amount"],
                "department": row.get("department", "Unknown"),
            })

    # 2. Vendor concentration
    if "vendor" in df.columns and "amount" in df.columns:
        total_spend = df["amount"].sum()
        vendor_spend = df.groupby("vendor")["amount"].sum()
        for vendor, amount in vendor_spend.items():
            share = amount / total_spend if total_spend > 0 else 0
            if share > 0.20 and amount > 5_000_000:
                anomalies.append({
                    "type": "Vendor Concentration",
                    "description": f"{vendor} received {share:.1%} of total contract spend (${amount:,.0f})",
                    "severity": "MEDIUM",
                    "vendor": vendor,
                    "amount": amount,
                    "department": "Multiple",
                })

    # 3. Repeated no-bid vendor
    if "type" in df.columns and "vendor" in df.columns:
        no_bid_counts = (
            df[df["type"].str.contains("No-Bid", case=False, na=False)]
            .groupby("vendor")
            .size()
        )
        for vendor, count in no_bid_counts.items():
            if count >= 2:
                anomalies.append({
                    "type": "Repeat No-Bid Vendor",
                    "description": f"{vendor} received {count} no-bid contracts in the dataset",
                    "severity": "HIGH",
                    "vendor": vendor,
                    "amount": df[df["vendor"] == vendor]["amount"].sum(),
                    "department": "Multiple",
                })

    # 4. AI enrichment (if Groq available)
    if anomalies:
        _enrich_anomalies_ai(anomalies, df)

    return anomalies


def _enrich_anomalies_ai(anomalies: list, df):
    """Add an AI-generated risk summary to the anomaly list."""
    summary_lines = "\n".join(
        f"- {a['type']}: {a['description']}" for a in anomalies[:8]
    )
    prompt = f"""You are a government accountability analyst reviewing California contract data anomalies.

Flagged anomalies:
{summary_lines}

In 2-3 sentences, describe the overall risk pattern and the top concern for California taxpayers.
Be specific, factual, and avoid speculation."""

    ai_text = _groq_complete(prompt, max_tokens=300)
    if ai_text and not ai_text.startswith("[Groq error"):
        # Attach as a special summary anomaly
        anomalies.insert(0, {
            "type": "AI Risk Summary",
            "description": ai_text,
            "severity": "INFO",
            "vendor": "Multiple",
            "amount": 0,
            "department": "System-Wide",
        })


# ── Lobbying Influence Score ──────────────────────────────────────────────────

def score_lobbying_influence(lobbying_df, contracts_df) -> list[dict]:
    """
    Cross-reference lobbying filings with contracts awarded.
    Returns ranked list of {entity, lobbying_spend, contracts_won, influence_score}.
    """
    if lobbying_df is None or contracts_df is None:
        return []
    if lobbying_df.empty or contracts_df.empty:
        return []

    # Aggregate lobbying spend per client
    lob_agg = (
        lobbying_df.groupby("client")["amount_spent"]
        .sum()
        .reset_index()
        .rename(columns={"client": "entity", "amount_spent": "lobbying_spend"})
    )

    # Aggregate contracts per vendor
    con_agg = (
        contracts_df.groupby("vendor")["amount"]
        .sum()
        .reset_index()
        .rename(columns={"vendor": "entity", "amount": "contracts_won"})
    )

    merged = lob_agg.merge(con_agg, on="entity", how="inner")
    if merged.empty:
        return []

    # Simple influence score: log ratio of contracts won per lobbying dollar
    import math
    results = []
    for _, row in merged.iterrows():
        if row["lobbying_spend"] > 0:
            score = (row["contracts_won"] / row["lobbying_spend"])
            results.append({
                "entity": row["entity"],
                "lobbying_spend": row["lobbying_spend"],
                "contracts_won": row["contracts_won"],
                "roi_ratio": score,
                "influence_score": min(10.0, math.log10(score + 1) * 3),
            })

    results.sort(key=lambda x: x["contracts_won"], reverse=True)
    return results


# ── Daily Red Flag Summary ────────────────────────────────────────────────────

def generate_daily_summary(contracts_df, lobbying_df, anomalies: list) -> str:
    """Generate a daily red-flag bulletin using AI or fallback."""
    n_anomalies = len([a for a in anomalies if a.get("severity") in ("HIGH", "MEDIUM")])
    total_no_bid = 0
    if contracts_df is not None and not contracts_df.empty and "type" in contracts_df.columns:
        total_no_bid = len(contracts_df[contracts_df["type"].str.contains("No-Bid", case=False, na=False)])

    prompt = f"""You are a daily briefing writer for a California government watchdog.

Today's data summary:
- Total contract records analyzed: {len(contracts_df) if contracts_df is not None else 0}
- No-bid contracts found: {total_no_bid}
- Anomalies flagged: {n_anomalies}
- Lobbying filings cross-referenced: {len(lobbying_df) if lobbying_df is not None else 0}

Top anomalies:
{chr(10).join(f"• {a['type']}: {a['description'][:100]}" for a in anomalies[:3] if a.get('severity') != 'INFO')}

Write a 3-bullet "Daily Red Flag Brief" that a California citizen could read in 30 seconds.
Start each bullet with an emoji. Be specific about dollar amounts where relevant."""

    ai_text = _groq_complete(prompt, max_tokens=400)
    if ai_text and not ai_text.startswith("[Groq error"):
        return ai_text

    # Fallback
    return f"""• **{n_anomalies} spending anomalies flagged** across {len(contracts_df) if contracts_df is not None else 0} contract records analyzed today.

• **{total_no_bid} no-bid contracts** identified — these bypass competitive procurement and warrant scrutiny.

• **Lobbying cross-reference active** — add your GROQ_API_KEY to enable AI-powered daily briefings with specific risk narratives.
"""
