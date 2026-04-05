"""
analysis.py — AI-powered analysis via LiteLLM (Bring Your Own Key).

Supports any LiteLLM-compatible provider:
  OpenAI, Anthropic, Groq, OpenRouter, DeepSeek, Qwen (Dashscope), and more.

All API keys are stored only in st.session_state — never on disk.
"""

import streamlit as st

try:
    import litellm
    litellm.suppress_debug_info = True
    _LITELLM_AVAILABLE = True
except ImportError:
    _LITELLM_AVAILABLE = False


# ── Provider catalogue ────────────────────────────────────────────────────────

PROVIDERS = {
    "OpenAI (ChatGPT)": {
        "prefix": "openai/",
        "default_model": "openai/gpt-4o-mini",
        "suggestions": ["openai/gpt-4o-mini", "openai/gpt-4o", "openai/gpt-3.5-turbo"],
        "key_hint": "sk-...",
        "key_url": "https://platform.openai.com/api-keys",
        "env_var": "OPENAI_API_KEY",
    },
    "Anthropic (Claude)": {
        "prefix": "anthropic/",
        "default_model": "anthropic/claude-3-haiku-20240307",
        "suggestions": [
            "anthropic/claude-3-haiku-20240307",
            "anthropic/claude-3-5-sonnet-20241022",
            "anthropic/claude-opus-4-6",
        ],
        "key_hint": "sk-ant-...",
        "key_url": "https://console.anthropic.com/settings/keys",
        "env_var": "ANTHROPIC_API_KEY",
    },
    "Groq (Llama / Mixtral)": {
        "prefix": "groq/",
        "default_model": "groq/llama3-70b-8192",
        "suggestions": ["groq/llama3-70b-8192", "groq/llama3-8b-8192", "groq/mixtral-8x7b-32768"],
        "key_hint": "gsk_...",
        "key_url": "https://console.groq.com",
        "env_var": "GROQ_API_KEY",
    },
    "OpenRouter (100+ models)": {
        "prefix": "openrouter/",
        "default_model": "openrouter/openai/gpt-4o-mini",
        "suggestions": [
            "openrouter/openai/gpt-4o-mini",
            "openrouter/anthropic/claude-3-haiku",
            "openrouter/meta-llama/llama-3-70b-instruct",
            "openrouter/mistralai/mistral-7b-instruct",
        ],
        "key_hint": "sk-or-...",
        "key_url": "https://openrouter.ai/keys",
        "env_var": "OPENROUTER_API_KEY",
    },
    "DeepSeek": {
        "prefix": "deepseek/",
        "default_model": "deepseek/deepseek-chat",
        "suggestions": ["deepseek/deepseek-chat", "deepseek/deepseek-coder"],
        "key_hint": "sk-...",
        "key_url": "https://platform.deepseek.com/api_keys",
        "env_var": "DEEPSEEK_API_KEY",
    },
    "Qwen / Alibaba (Dashscope)": {
        "prefix": "dashscope/",
        "default_model": "dashscope/qwen-turbo",
        "suggestions": ["dashscope/qwen-turbo", "dashscope/qwen-plus", "dashscope/qwen-max"],
        "key_hint": "sk-...",
        "key_url": "https://dashscope.aliyuncs.com",
        "env_var": "DASHSCOPE_API_KEY",
    },
    "Custom (any LiteLLM model)": {
        "prefix": "",
        "default_model": "openai/gpt-4o-mini",
        "suggestions": [],
        "key_hint": "your-api-key",
        "key_url": "https://docs.litellm.ai/docs/providers",
        "env_var": "",
    },
}


# ── Session state helpers ─────────────────────────────────────────────────────

def _get_model() -> str:
    return st.session_state.get("llm_model", "")


def _get_key() -> str:
    return st.session_state.get("llm_api_key", "")


def llm_ready() -> bool:
    """True only when a key has been validated this session."""
    return bool(st.session_state.get("llm_validated", False))


def llm_status_badge() -> str:
    """Return a short status string for display."""
    if llm_ready():
        model = _get_model()
        return f"✅ AI active · `{model}`"
    return "⚠️ No API key — data views still work"


# ── Core completion ───────────────────────────────────────────────────────────

def _complete(prompt: str, system: str = "", max_tokens: int = 1200) -> str | None:
    """
    Call the user-chosen LLM via LiteLLM.
    Returns response text, or None if unavailable / error.
    """
    if not _LITELLM_AVAILABLE:
        return None
    if not llm_ready():
        return None

    model = _get_model()
    api_key = _get_key()
    if not model or not api_key:
        return None

    messages = []
    if system:
        messages.append({"role": "system", "content": system})
    messages.append({"role": "user", "content": prompt})

    try:
        resp = litellm.completion(
            model=model,
            api_key=api_key,
            messages=messages,
            max_tokens=max_tokens,
            temperature=0.3,
        )
        return resp.choices[0].message.content.strip()
    except Exception as e:
        st.session_state["llm_last_error"] = str(e)
        return f"[LLM error: {e}]"


# ── Connection test ───────────────────────────────────────────────────────────

def test_llm_connection(model: str, api_key: str) -> tuple[bool, str]:
    """
    Send a minimal 'hello' completion to verify the key/model works.
    Returns (success: bool, message: str).
    """
    if not _LITELLM_AVAILABLE:
        return False, "litellm is not installed. Run: pip install litellm"
    if not model or not api_key:
        return False, "Model and API key are required."
    try:
        resp = litellm.completion(
            model=model,
            api_key=api_key,
            messages=[{"role": "user", "content": "Reply with exactly: OK"}],
            max_tokens=10,
            temperature=0,
        )
        text = resp.choices[0].message.content.strip()
        return True, f"Connected! Model replied: \"{text}\""
    except Exception as e:
        return False, f"Connection failed: {e}"


# ── Bill Summarizer ───────────────────────────────────────────────────────────

def summarize_bill(bill_number: str, bill_data: dict, zip_code: str = "") -> dict:
    """
    Summarize a CA bill.
    Uses LiteLLM if a key is validated; returns structured fallback otherwise.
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

Provide your analysis in EXACTLY this format:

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

    ai_result = _complete(prompt, system=system, max_tokens=1200)

    if ai_result and not ai_result.startswith("[LLM error"):
        return {"ai_summary": ai_result, "source": "litellm"}

    if ai_result and ai_result.startswith("[LLM error"):
        return {"ai_summary": f"⚠️ AI error: {ai_result}", "source": "error"}

    # Fallback (no key or litellm not available)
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
*Connect an LLM provider in the sidebar ⚙️ to enable AI-powered analysis.*
""",
        "source": "fallback",
    }


# ── Contract Anomaly Detection ────────────────────────────────────────────────

def detect_contract_anomalies(df) -> list[dict]:
    """
    Flag suspicious contract patterns.
    Rule-based detection always runs; AI enrichment requires a validated key.
    """
    anomalies = []
    if df is None or df.empty:
        return anomalies

    # 1. No-bid contracts > $1M
    if "type" in df.columns and "amount" in df.columns:
        no_bid = df[
            (df["type"].str.contains("No-Bid", case=False, na=False)) &
            (df["amount"] > 1_000_000)
        ]
        for _, row in no_bid.iterrows():
            anomalies.append({
                "type": "No-Bid Contract",
                "description": f"{row.get('vendor', 'Unknown')} received ${row['amount']:,.0f} without competitive bidding",
                "severity": "HIGH" if row["amount"] > 10_000_000 else "MEDIUM",
                "vendor": row.get("vendor", "Unknown"),
                "amount": row["amount"],
                "department": row.get("department", "Unknown"),
            })

    # 2. Vendor concentration > 20% of total spend
    if "vendor" in df.columns and "amount" in df.columns:
        total_spend = df["amount"].sum()
        for vendor, amount in df.groupby("vendor")["amount"].sum().items():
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

    # 3. Repeat no-bid vendor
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

    # 4. AI enrichment (only if LLM connected)
    if anomalies and llm_ready():
        _enrich_anomalies_ai(anomalies)

    return anomalies


def _enrich_anomalies_ai(anomalies: list):
    """Add an AI-generated risk summary to the anomaly list."""
    summary_lines = "\n".join(
        f"- {a['type']}: {a['description']}" for a in anomalies[:8]
    )
    prompt = f"""You are a government accountability analyst reviewing California contract data anomalies.

Flagged anomalies:
{summary_lines}

In 2-3 sentences, describe the overall risk pattern and the top concern for California taxpayers.
Be specific, factual, and avoid speculation."""

    ai_text = _complete(prompt, max_tokens=300)
    if ai_text and not ai_text.startswith("[LLM error"):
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
    """Cross-reference lobbying filings with contracts awarded."""
    if lobbying_df is None or contracts_df is None:
        return []
    if lobbying_df.empty or contracts_df.empty:
        return []

    import math

    lob_agg = (
        lobbying_df.groupby("client")["amount_spent"]
        .sum()
        .reset_index()
        .rename(columns={"client": "entity", "amount_spent": "lobbying_spend"})
    )
    con_agg = (
        contracts_df.groupby("vendor")["amount"]
        .sum()
        .reset_index()
        .rename(columns={"vendor": "entity", "amount": "contracts_won"})
    )
    merged = lob_agg.merge(con_agg, on="entity", how="inner")
    if merged.empty:
        return []

    results = []
    for _, row in merged.iterrows():
        if row["lobbying_spend"] > 0:
            score = row["contracts_won"] / row["lobbying_spend"]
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
    """Generate a daily red-flag bulletin using AI or rule-based fallback."""
    n_anomalies = len([a for a in anomalies if a.get("severity") in ("HIGH", "MEDIUM")])
    total_no_bid = 0
    if contracts_df is not None and not contracts_df.empty and "type" in contracts_df.columns:
        total_no_bid = len(contracts_df[contracts_df["type"].str.contains("No-Bid", case=False, na=False)])

    prompt = f"""You are a daily briefing writer for a California government watchdog.

Today's data summary:
- Total contract records: {len(contracts_df) if contracts_df is not None else 0}
- No-bid contracts: {total_no_bid}
- Anomalies flagged: {n_anomalies}
- Lobbying filings: {len(lobbying_df) if lobbying_df is not None else 0}

Top anomalies:
{chr(10).join(f"• {a['type']}: {a['description'][:100]}" for a in anomalies[:3] if a.get('severity') != 'INFO')}

Write a 3-bullet "Daily Red Flag Brief" a California citizen can read in 30 seconds.
Start each bullet with an emoji. Be specific about dollar amounts where relevant."""

    ai_text = _complete(prompt, max_tokens=400)
    if ai_text and not ai_text.startswith("[LLM error"):
        return ai_text

    return f"""🔴 **{n_anomalies} spending anomalies flagged** across {len(contracts_df) if contracts_df is not None else 0} contract records analyzed today.

🟡 **{total_no_bid} no-bid contracts** identified — these bypass competitive procurement and warrant scrutiny.

💡 **Connect an LLM provider** in the sidebar ⚙️ for AI-powered daily briefings with specific risk narratives.
"""
