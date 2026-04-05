"""
CA GovLens — AI that reads the data California politicians hope you won't.
Streamlit dashboard for CA state & local government transparency.
"""

import streamlit as st
import pandas as pd

from data_fetch import fetch_spending_data, fetch_contracts_data, fetch_lobbying_data, fetch_bill_text
from analysis import summarize_bill, detect_contract_anomalies, score_lobbying_influence, generate_daily_summary
import graphs
from utils.helpers import format_currency, normalize_bill_number, display_metric_card

# ── Page Config ───────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="CA GovLens",
    page_icon="🔍",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ── Global CSS ────────────────────────────────────────────────────────────────
st.markdown("""
<style>
    [data-testid="stAppViewContainer"] { background-color: #F5F5F0; }
    [data-testid="stSidebar"] { background-color: #003865; }
    [data-testid="stSidebar"] * { color: white !important; }
    [data-testid="stSidebar"] .stSelectbox label { color: white !important; }
    h1, h2, h3 { color: #003865; }
    .stTabs [data-baseweb="tab"] { font-size: 1rem; padding: 10px 20px; }
    .stTabs [aria-selected="true"] { border-bottom: 3px solid #003865; }
    .anomaly-high {
        background: #FFF0F0; border-left: 4px solid #C4122F;
        padding: 12px 16px; border-radius: 4px; margin: 6px 0;
    }
    .anomaly-medium {
        background: #FFF8E1; border-left: 4px solid #F5A800;
        padding: 12px 16px; border-radius: 4px; margin: 6px 0;
    }
    .anomaly-info {
        background: #E8F5E9; border-left: 4px solid #4CAF50;
        padding: 12px 16px; border-radius: 4px; margin: 6px 0;
    }
    .ca-header {
        background: linear-gradient(135deg, #003865 0%, #1B6DBE 100%);
        color: white; padding: 24px 32px; border-radius: 12px;
        margin-bottom: 24px;
    }
</style>
""", unsafe_allow_html=True)


# ── Sidebar ───────────────────────────────────────────────────────────────────
with st.sidebar:
    st.markdown("## 🔍 CA GovLens")
    st.markdown("*AI transparency for California government*")
    st.divider()

    groq_configured = False
    try:
        key = st.secrets.get("GROQ_API_KEY", "")
        groq_configured = bool(key) and not key.startswith("gsk_xxx")
    except Exception:
        pass

    if groq_configured:
        st.success("✅ AI Analysis Active")
    else:
        st.warning("⚠️ Add GROQ_API_KEY for AI features")
        st.markdown(
            "Get a free key at [console.groq.com](https://console.groq.com) "
            "then add it to `.streamlit/secrets.toml`."
        )

    st.divider()
    st.markdown("**Data Sources**")
    st.markdown("• [Open FI$Cal](https://open.fiscal.ca.gov/)")
    st.markdown("• [data.ca.gov](https://data.ca.gov/)")
    st.markdown("• [CAL-ACCESS](https://cal-access.sos.ca.gov/)")
    st.markdown("• [CA Legislature](https://leginfo.legislature.ca.gov/)")
    st.divider()
    st.markdown("*Open source • Nonpartisan*")
    st.markdown("[⭐ Star on GitHub](https://github.com/Lameda12/ca-govlens)")


# ── Header ────────────────────────────────────────────────────────────────────
st.markdown("""
<div class="ca-header">
    <h1 style="color:white;margin:0;font-size:2.2em">🔍 CA GovLens</h1>
    <p style="color:#B3C9E0;margin:6px 0 0;font-size:1.05em">
        AI that reads the data California politicians hope you won't.
    </p>
</div>
""", unsafe_allow_html=True)


# ── Load Data (shared across tabs) ───────────────────────────────────────────
@st.cache_data(show_spinner=False)
def load_all_data():
    with st.spinner("Loading California government data..."):
        contracts = fetch_contracts_data()
        lobbying = fetch_lobbying_data()
        spending = fetch_spending_data()
    return contracts, lobbying, spending

contracts_df, lobbying_df, spending_df = load_all_data()

# Precompute anomalies once
@st.cache_data(show_spinner=False)
def get_anomalies(_df):
    return detect_contract_anomalies(_df)

anomalies = get_anomalies(contracts_df)


# ── Tabs ──────────────────────────────────────────────────────────────────────
tab1, tab2, tab3, tab4 = st.tabs([
    "📜 Bills & Legislation",
    "💰 Spending & Contracts",
    "🕸️ Lobbying Mapper",
    "🔔 Alerts & Home",
])


# ═══════════════════════════════════════════════════════════════════════════════
# TAB 1 — BILL SUMMARIZER
# ═══════════════════════════════════════════════════════════════════════════════
with tab1:
    st.subheader("📜 California Bill Summarizer")
    st.markdown(
        "Enter any California bill number to get an AI-powered plain-English summary, "
        "cost breakdown, and analysis of special interest involvement."
    )

    col1, col2 = st.columns([2, 1])
    with col1:
        bill_input = st.text_input(
            "Bill Number",
            placeholder="e.g. SB 1, AB 100, SB 123",
            help="Supports AB, SB, ACA, SCA, AJR, SJR formats",
        )
    with col2:
        zip_code = st.text_input("Your ZIP Code (optional)", placeholder="e.g. 94105")

    col_btn, col_try = st.columns([1, 3])
    with col_btn:
        analyze_btn = st.button("🔍 Analyze Bill", type="primary", use_container_width=True)
    with col_try:
        st.markdown(
            "<small>Try: <code>SB 1</code> · <code>AB 100</code> · <code>SB 123</code></small>",
            unsafe_allow_html=True,
        )

    if analyze_btn and bill_input:
        bill_number = normalize_bill_number(bill_input)
        st.divider()

        with st.spinner(f"Fetching {bill_number} from CA Legislature..."):
            bill_data = fetch_bill_text(bill_number)

        # Bill header
        col_info, col_link = st.columns([3, 1])
        with col_info:
            st.markdown(f"### {bill_data.get('title', bill_number)}")
            status_color = {"Chaptered": "🟢", "In Committee": "🟡", "Active": "🔵"}.get(
                bill_data.get("status", ""), "⚪"
            )
            st.markdown(
                f"**Status:** {status_color} {bill_data.get('status', 'Unknown')}  "
                f"&nbsp;|&nbsp; **Authors:** {bill_data.get('authors', 'Unknown')}"
            )
        with col_link:
            if bill_data.get("url"):
                st.link_button("📄 Full Text (leginfo.ca.gov)", bill_data["url"], use_container_width=True)

        # AI Summary
        with st.spinner("Generating AI analysis..."):
            summary = summarize_bill(bill_number, bill_data, zip_code)

        if summary.get("source") == "groq":
            st.success("✨ AI-powered analysis (Groq Llama-3-70B)")
        else:
            st.info("💡 Showing structured summary — add GROQ_API_KEY for AI analysis")

        st.markdown(summary["ai_summary"])

        # Related lobbying
        st.divider()
        st.markdown("#### 💼 Lobbying Activity for This Bill")
        if lobbying_df is not None and not lobbying_df.empty and "bill_number" in lobbying_df.columns:
            related = lobbying_df[lobbying_df["bill_number"] == bill_number]
            if not related.empty:
                display_cols = ["lobbyist_name", "firm", "client", "amount_spent", "issue"]
                show_cols = [c for c in display_cols if c in related.columns]
                st.dataframe(
                    related[show_cols].rename(columns={
                        "lobbyist_name": "Lobbyist", "firm": "Firm",
                        "client": "Client", "amount_spent": "Spent ($)", "issue": "Issue",
                    }),
                    use_container_width=True,
                    hide_index=True,
                )
            else:
                st.info(f"No lobbying records found for {bill_number} in current dataset.")
        else:
            st.info("Lobbying data unavailable.")

    elif not bill_input and analyze_btn:
        st.warning("Please enter a bill number.")


# ═══════════════════════════════════════════════════════════════════════════════
# TAB 2 — SPENDING & CONTRACTS
# ═══════════════════════════════════════════════════════════════════════════════
with tab2:
    st.subheader("💰 CA Spending & Procurement Explorer")

    # Top metrics
    total_contracts = contracts_df["amount"].sum() if contracts_df is not None and not contracts_df.empty else 0
    no_bid_count = (
        len(contracts_df[contracts_df["type"].str.contains("No-Bid", case=False, na=False)])
        if contracts_df is not None and not contracts_df.empty and "type" in contracts_df.columns
        else 0
    )
    total_spend = spending_df["amount"].sum() if spending_df is not None and not spending_df.empty else 0
    high_anomalies = len([a for a in anomalies if a.get("severity") == "HIGH"])

    m1, m2, m3, m4 = st.columns(4)
    with m1:
        display_metric_card("Total Contracts", format_currency(total_contracts), color="#003865")
    with m2:
        display_metric_card("No-Bid Contracts", str(no_bid_count), color="#C4122F")
    with m3:
        display_metric_card("Total State Spending", format_currency(total_spend), color="#1B6DBE")
    with m4:
        display_metric_card("High-Risk Anomalies", str(high_anomalies), color="#F5A800")

    st.divider()

    # Filters
    col_f1, col_f2, col_f3 = st.columns(3)
    with col_f1:
        dept_options = ["All Departments"]
        if contracts_df is not None and "department" in contracts_df.columns:
            dept_options += sorted(contracts_df["department"].dropna().unique().tolist())
        selected_dept = st.selectbox("Filter by Department", dept_options)
    with col_f2:
        type_options = ["All Types"]
        if contracts_df is not None and "type" in contracts_df.columns:
            type_options += sorted(contracts_df["type"].dropna().unique().tolist())
        selected_type = st.selectbox("Contract Type", type_options)
    with col_f3:
        min_amount = st.number_input("Min Amount ($)", value=0, step=100000, format="%d")

    # Filter data
    filtered_contracts = contracts_df.copy() if contracts_df is not None else pd.DataFrame()
    if not filtered_contracts.empty:
        if selected_dept != "All Departments":
            filtered_contracts = filtered_contracts[filtered_contracts["department"] == selected_dept]
        if selected_type != "All Types" and "type" in filtered_contracts.columns:
            filtered_contracts = filtered_contracts[filtered_contracts["type"] == selected_type]
        if "amount" in filtered_contracts.columns:
            filtered_contracts = filtered_contracts[filtered_contracts["amount"] >= min_amount]

    # Charts row
    col_c1, col_c2 = st.columns(2)
    with col_c1:
        st.plotly_chart(graphs.top_vendors_chart(filtered_contracts), use_container_width=True)
    with col_c2:
        st.plotly_chart(graphs.contract_type_breakdown(filtered_contracts), use_container_width=True)

    # Spending charts
    col_s1, col_s2 = st.columns(2)
    with col_s1:
        st.plotly_chart(graphs.spending_by_department(spending_df), use_container_width=True)
    with col_s2:
        st.plotly_chart(graphs.spending_by_category(spending_df), use_container_width=True)

    st.plotly_chart(graphs.spending_trend(spending_df), use_container_width=True)

    # Contracts DataFrame
    st.divider()
    st.markdown("#### 📋 Contract Records")
    st.caption(f"Showing {len(filtered_contracts):,} contracts")

    if not filtered_contracts.empty:
        display_df = filtered_contracts.copy()
        if "amount" in display_df.columns:
            display_df["amount_fmt"] = display_df["amount"].apply(format_currency)

        show_cols = [c for c in ["contract_id", "department", "vendor", "amount_fmt", "type", "award_date", "description"]
                     if c in display_df.columns]
        rename_map = {"contract_id": "ID", "department": "Department", "vendor": "Vendor",
                      "amount_fmt": "Amount", "type": "Type", "award_date": "Award Date",
                      "description": "Description"}
        st.dataframe(
            display_df[show_cols].rename(columns=rename_map),
            use_container_width=True,
            hide_index=True,
        )

        # Download
        csv = filtered_contracts.to_csv(index=False)
        st.download_button(
            "⬇️ Download CSV",
            data=csv,
            file_name="ca_contracts_filtered.csv",
            mime="text/csv",
        )
    else:
        st.info("No contracts match the current filters.")

    # Anomaly section
    st.divider()
    st.markdown("#### 🚨 AI-Detected Anomalies")

    if anomalies:
        st.plotly_chart(graphs.anomaly_severity_chart(anomalies), use_container_width=True)
        for anomaly in anomalies:
            sev = anomaly.get("severity", "INFO")
            css_class = {"HIGH": "anomaly-high", "MEDIUM": "anomaly-medium"}.get(sev, "anomaly-info")
            icon = {"HIGH": "🔴", "MEDIUM": "🟡", "INFO": "🟢"}.get(sev, "⚪")
            st.markdown(
                f"""<div class="{css_class}">
                    <strong>{icon} {anomaly['type']}</strong>
                    &nbsp;<span style="background:#E0E0E0;padding:2px 8px;border-radius:10px;font-size:0.75em">{sev}</span><br>
                    {anomaly['description']}<br>
                    <small style="color:#666">Dept: {anomaly.get('department','—')} &nbsp;|&nbsp; Value: {format_currency(anomaly.get('amount',0))}</small>
                </div>""",
                unsafe_allow_html=True,
            )
    else:
        st.success("✅ No anomalies detected in the current dataset.")


# ═══════════════════════════════════════════════════════════════════════════════
# TAB 3 — LOBBYING MAPPER
# ═══════════════════════════════════════════════════════════════════════════════
with tab3:
    st.subheader("🕸️ Lobbying → Contract Influence Mapper")
    st.markdown(
        "Cross-references CAL-ACCESS lobbying filings with state contracts to reveal "
        "**who lobbied → who got the money**."
    )

    # Top influence scores
    influence_scores = score_lobbying_influence(lobbying_df, contracts_df)
    if influence_scores:
        st.markdown("#### 🏆 Top Influence Scores (Lobbying $ → Contracts Won)")
        score_df = pd.DataFrame(influence_scores)
        score_display = score_df[["entity", "lobbying_spend", "contracts_won", "roi_ratio"]].copy()
        score_display["lobbying_spend"] = score_display["lobbying_spend"].apply(format_currency)
        score_display["contracts_won"] = score_display["contracts_won"].apply(format_currency)
        score_display["roi_ratio"] = score_display["roi_ratio"].apply(lambda x: f"{x:,.1f}x return")
        st.dataframe(
            score_display.rename(columns={
                "entity": "Company", "lobbying_spend": "Lobbied ($)",
                "contracts_won": "Contracts Won ($)", "roi_ratio": "ROI Ratio",
            }),
            use_container_width=True,
            hide_index=True,
        )

    st.divider()

    # Network graph
    st.markdown("#### 🕸️ Influence Network")
    st.caption("Yellow = Lobbyist · Red = Company · Blue = Agency · Green = Bill")
    with st.spinner("Building network graph..."):
        network_fig = graphs.lobbying_network_graph(lobbying_df, contracts_df)
    st.plotly_chart(network_fig, use_container_width=True)

    # Lobbying spend chart
    col_l1, col_l2 = st.columns(2)
    with col_l1:
        st.plotly_chart(graphs.lobbying_spend_by_client(lobbying_df), use_container_width=True)
    with col_l2:
        # Lobbying by target agency
        if lobbying_df is not None and not lobbying_df.empty and "target_agency" in lobbying_df.columns:
            agency_spend = (
                lobbying_df.groupby("target_agency")["amount_spent"]
                .sum()
                .reset_index()
                .sort_values("amount_spent", ascending=True)
                .tail(10)
            )
            import plotly.express as px
            fig_agency = px.bar(
                agency_spend,
                x="amount_spent", y="target_agency", orientation="h",
                title="🏛️ Lobbying Spend by Target Agency",
                labels={"amount_spent": "Total Spend ($)", "target_agency": "Agency"},
                color_discrete_sequence=["#003865"],
                text=agency_spend["amount_spent"].apply(format_currency),
            )
            fig_agency.update_traces(textposition="outside")
            fig_agency.update_layout(
                plot_bgcolor="white", paper_bgcolor="white",
                height=420, margin=dict(l=20, r=80, t=50, b=20),
                coloraxis_showscale=False,
            )
            st.plotly_chart(fig_agency, use_container_width=True)

    # Raw lobbying table
    st.divider()
    st.markdown("#### 📋 Lobbying Records")
    if lobbying_df is not None and not lobbying_df.empty:
        search_term = st.text_input("🔎 Search lobbying records", placeholder="company, lobbyist, bill...")
        filtered_lob = lobbying_df
        if search_term:
            mask = lobbying_df.apply(
                lambda col: col.astype(str).str.contains(search_term, case=False, na=False)
            ).any(axis=1)
            filtered_lob = lobbying_df[mask]

        display_cols = [c for c in ["lobbyist_name", "firm", "client", "target_agency", "bill_number", "amount_spent", "issue"]
                        if c in filtered_lob.columns]
        rename_map = {
            "lobbyist_name": "Lobbyist", "firm": "Firm", "client": "Client",
            "target_agency": "Target Agency", "bill_number": "Bill",
            "amount_spent": "Spent ($)", "issue": "Issue",
        }
        st.dataframe(
            filtered_lob[display_cols].rename(columns=rename_map),
            use_container_width=True,
            hide_index=True,
        )
    else:
        st.info("No lobbying data available.")


# ═══════════════════════════════════════════════════════════════════════════════
# TAB 4 — ALERTS & HOME
# ═══════════════════════════════════════════════════════════════════════════════
with tab4:
    st.subheader("🔔 Daily Red-Flag Brief & Search")

    # Daily summary
    with st.spinner("Generating daily summary..."):
        daily_brief = generate_daily_summary(contracts_df, lobbying_df, anomalies)

    st.markdown(
        f"""
        <div style="background:white;border-radius:10px;padding:20px 24px;
                    box-shadow:0 2px 8px rgba(0,0,0,0.08);margin-bottom:20px">
            <h3 style="color:#003865;margin-top:0">📰 Today's Government Accountability Brief</h3>
            {daily_brief.replace(chr(10), '<br>')}
        </div>
        """,
        unsafe_allow_html=True,
    )

    # Global search
    st.divider()
    st.markdown("#### 🔎 Search All Data")
    global_search = st.text_input("Search across contracts, lobbying, and spending data", placeholder="e.g. AquaTech, SB 1089, Transportation...")

    if global_search:
        results_shown = 0
        for label, df in [("Contracts", contracts_df), ("Lobbying", lobbying_df), ("Spending", spending_df)]:
            if df is not None and not df.empty:
                mask = df.apply(
                    lambda col: col.astype(str).str.contains(global_search, case=False, na=False)
                ).any(axis=1)
                hits = df[mask]
                if not hits.empty:
                    st.markdown(f"**{label}** — {len(hits)} result(s)")
                    st.dataframe(hits.head(10), use_container_width=True, hide_index=True)
                    results_shown += len(hits)

        if results_shown == 0:
            st.info(f'No results found for "{global_search}".')

    # Summary stats
    st.divider()
    st.markdown("#### 📊 Data Overview")

    col_o1, col_o2, col_o3 = st.columns(3)
    with col_o1:
        n_contracts = len(contracts_df) if contracts_df is not None else 0
        n_vendors = contracts_df["vendor"].nunique() if contracts_df is not None and "vendor" in contracts_df.columns else 0
        display_metric_card("Contract Records", f"{n_contracts:,}")
        display_metric_card("Unique Vendors", f"{n_vendors:,}", color="#1B6DBE")
    with col_o2:
        n_lob = len(lobbying_df) if lobbying_df is not None else 0
        n_clients = lobbying_df["client"].nunique() if lobbying_df is not None and "client" in lobbying_df.columns else 0
        display_metric_card("Lobbying Filings", f"{n_lob:,}", color="#C4122F")
        display_metric_card("Corporate Clients", f"{n_clients:,}", color="#C4122F")
    with col_o3:
        n_spending = len(spending_df) if spending_df is not None else 0
        n_depts = spending_df["department"].nunique() if spending_df is not None and "department" in spending_df.columns else 0
        display_metric_card("Spending Records", f"{n_spending:,}", color="#4CAF50")
        display_metric_card("Departments Tracked", f"{n_depts:,}", color="#4CAF50")

    # About section
    st.divider()
    st.markdown("""
    #### ℹ️ About CA GovLens

    CA GovLens is an open-source civic-tech tool that makes California government data
    **instantly legible** to everyday residents.

    Inspired by Andrej Karpathy's idea of *reversing the legibility barrier*—governments
    publish data in formats designed to be technically public but practically unreadable.
    CA GovLens uses AI to close that gap.

    **What we track:**
    - 📜 Bills passing through the CA Legislature
    - 💰 State contracts & procurement (Open FI$Cal, data.ca.gov)
    - 🕸️ Lobbying filings (CAL-ACCESS)
    - 🚨 Anomalies: no-bid contracts, vendor concentration, spending spikes

    **Open source:** [github.com/Lameda12/ca-govlens](https://github.com/Lameda12/ca-govlens)
    """)
