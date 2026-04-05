"""
graphs.py — Plotly charts and NetworkX graphs for CA GovLens.
"""

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import networkx as nx

from utils.helpers import ca_color_palette, format_currency

_COLORS = ca_color_palette()


# ── Spending Charts ───────────────────────────────────────────────────────────

def spending_by_department(df: pd.DataFrame) -> go.Figure:
    """Bar chart of total spending by department."""
    if df is None or df.empty:
        return _empty_figure("No spending data available")

    agg = (
        df.groupby("department")["amount"]
        .sum()
        .reset_index()
        .sort_values("amount", ascending=True)
        .tail(15)
    )

    fig = px.bar(
        agg,
        x="amount",
        y="department",
        orientation="h",
        title="💰 Total Spending by Department",
        labels={"amount": "Total Expenditure ($)", "department": "Department"},
        color="amount",
        color_continuous_scale=[[0, "#E8EDF2"], [1, "#003865"]],
        text=agg["amount"].apply(format_currency),
    )
    fig.update_traces(textposition="outside")
    fig.update_layout(
        coloraxis_showscale=False,
        plot_bgcolor="white",
        paper_bgcolor="white",
        height=500,
        margin=dict(l=20, r=80, t=50, b=20),
        font=dict(family="sans-serif"),
    )
    return fig


def spending_trend(df: pd.DataFrame) -> go.Figure:
    """Line chart showing spending trend over time."""
    if df is None or df.empty or "quarter" not in df.columns:
        return _empty_figure("No trend data available")

    agg = df.groupby(["fiscal_year", "quarter"])["amount"].sum().reset_index()
    agg["period"] = agg["fiscal_year"].astype(str) + " " + agg["quarter"].astype(str)
    agg = agg.sort_values("period")

    fig = px.line(
        agg,
        x="period",
        y="amount",
        title="📈 Spending Trend by Quarter",
        labels={"amount": "Total Expenditure ($)", "period": "Period"},
        markers=True,
        color_discrete_sequence=[_COLORS[0]],
    )
    fig.update_traces(line_width=3, marker_size=8)
    fig.update_layout(
        plot_bgcolor="white",
        paper_bgcolor="white",
        xaxis_tickangle=-30,
        height=380,
        margin=dict(l=20, r=20, t=50, b=60),
    )
    return fig


def spending_by_category(df: pd.DataFrame) -> go.Figure:
    """Pie chart of spending by category."""
    if df is None or df.empty or "category" not in df.columns:
        return _empty_figure("No category data available")

    agg = df.groupby("category")["amount"].sum().reset_index()

    fig = px.pie(
        agg,
        names="category",
        values="amount",
        title="🏛️ Spending by Category",
        color_discrete_sequence=_COLORS,
        hole=0.4,
    )
    fig.update_traces(textposition="inside", textinfo="percent+label")
    fig.update_layout(
        paper_bgcolor="white",
        height=400,
        margin=dict(l=20, r=20, t=50, b=20),
    )
    return fig


# ── Contracts Charts ──────────────────────────────────────────────────────────

def top_vendors_chart(df: pd.DataFrame) -> go.Figure:
    """Horizontal bar chart of top vendors by total contract value."""
    if df is None or df.empty or "vendor" not in df.columns:
        return _empty_figure("No vendor data available")

    agg = (
        df.groupby("vendor")["amount"]
        .sum()
        .reset_index()
        .sort_values("amount", ascending=True)
        .tail(12)
    )

    colors = [
        "#C4122F" if v in df[df["type"].str.contains("No-Bid", case=False, na=False)]["vendor"].values else "#003865"
        for v in agg["vendor"]
    ] if "type" in df.columns else [_COLORS[0]] * len(agg)

    fig = go.Figure(go.Bar(
        x=agg["amount"],
        y=agg["vendor"],
        orientation="h",
        marker_color=colors,
        text=[format_currency(v) for v in agg["amount"]],
        textposition="outside",
    ))
    fig.update_layout(
        title="🏢 Top Vendors by Contract Value<br><sup style='color:#C4122F'>■</sup> Red = has no-bid contracts",
        plot_bgcolor="white",
        paper_bgcolor="white",
        height=450,
        xaxis_title="Total Contract Value ($)",
        yaxis_title="",
        margin=dict(l=20, r=80, t=60, b=20),
    )
    return fig


def contract_type_breakdown(df: pd.DataFrame) -> go.Figure:
    """Grouped bar showing competitive vs no-bid by department."""
    if df is None or df.empty or "type" not in df.columns:
        return _empty_figure("No contract type data available")

    agg = df.groupby(["department", "type"])["amount"].sum().reset_index()
    fig = px.bar(
        agg,
        x="department",
        y="amount",
        color="type",
        barmode="group",
        title="⚖️ Competitive vs No-Bid Contracts by Department",
        labels={"amount": "Total Value ($)", "department": "Department", "type": "Contract Type"},
        color_discrete_map={"Competitive Bid": "#003865", "No-Bid": "#C4122F"},
    )
    fig.update_layout(
        plot_bgcolor="white",
        paper_bgcolor="white",
        xaxis_tickangle=-35,
        height=420,
        margin=dict(l=20, r=20, t=50, b=100),
    )
    return fig


# ── Lobbying Network Graph ────────────────────────────────────────────────────

def lobbying_network_graph(lobbying_df: pd.DataFrame, contracts_df: pd.DataFrame) -> go.Figure:
    """
    NetworkX + Plotly network graph:
    Nodes: lobbyists, clients (companies), agencies, bills
    Edges: lobbied_for, received_contract
    """
    if lobbying_df is None or lobbying_df.empty:
        return _empty_figure("No lobbying data available")

    G = nx.DiGraph()

    # Add nodes and edges from lobbying data
    for _, row in lobbying_df.iterrows():
        lobbyist = row.get("lobbyist_name", "Unknown")
        client = row.get("client", "Unknown")
        agency = row.get("target_agency", "Unknown")
        bill = row.get("bill_number", "")

        G.add_node(lobbyist, node_type="lobbyist", size=15)
        G.add_node(client, node_type="company", size=20)
        G.add_node(agency, node_type="agency", size=25)

        G.add_edge(lobbyist, client, edge_type="represents", weight=row.get("amount_spent", 0))
        G.add_edge(client, agency, edge_type="lobbied", weight=row.get("amount_spent", 0))

        if bill:
            G.add_node(bill, node_type="bill", size=10)
            G.add_edge(client, bill, edge_type="lobbied_for", weight=1)

    # Add contract edges
    if contracts_df is not None and not contracts_df.empty:
        for _, row in contracts_df.iterrows():
            vendor = row.get("vendor", "")
            dept = row.get("department", "")
            if vendor and dept and G.has_node(vendor):
                G.add_edge(vendor, dept, edge_type="won_contract", weight=row.get("amount", 0))

    # Spring layout
    pos = nx.spring_layout(G, k=2.5, seed=42)

    # Node styling
    _type_colors = {
        "lobbyist": "#F5A800",
        "company": "#C4122F",
        "agency": "#003865",
        "bill": "#4CAF50",
    }
    _type_symbols = {"lobbyist": "circle", "company": "square", "agency": "diamond", "bill": "triangle-up"}

    node_traces = {}
    for node, attrs in G.nodes(data=True):
        ntype = attrs.get("node_type", "company")
        if ntype not in node_traces:
            node_traces[ntype] = {"x": [], "y": [], "text": [], "name": ntype.capitalize()}
        x, y = pos[node]
        node_traces[ntype]["x"].append(x)
        node_traces[ntype]["y"].append(y)
        node_traces[ntype]["text"].append(node)

    # Edge traces
    edge_x, edge_y = [], []
    for u, v in G.edges():
        x0, y0 = pos[u]
        x1, y1 = pos[v]
        edge_x += [x0, x1, None]
        edge_y += [y0, y1, None]

    fig = go.Figure()

    # Draw edges
    fig.add_trace(go.Scatter(
        x=edge_x, y=edge_y,
        mode="lines",
        line=dict(width=0.8, color="#CCCCCC"),
        hoverinfo="none",
        name="Connections",
        showlegend=False,
    ))

    # Draw nodes by type
    for ntype, trace in node_traces.items():
        fig.add_trace(go.Scatter(
            x=trace["x"], y=trace["y"],
            mode="markers+text",
            text=trace["text"],
            textposition="top center",
            textfont=dict(size=9),
            marker=dict(
                size=14,
                color=_type_colors.get(ntype, "#888"),
                symbol=_type_symbols.get(ntype, "circle"),
                line=dict(width=1, color="white"),
            ),
            name=trace["name"],
            hovertext=trace["text"],
            hoverinfo="text",
        ))

    fig.update_layout(
        title="🕸️ Lobbying → Agency → Contract Network",
        showlegend=True,
        hovermode="closest",
        plot_bgcolor="white",
        paper_bgcolor="white",
        height=580,
        xaxis=dict(showgrid=False, zeroline=False, showticklabels=False),
        yaxis=dict(showgrid=False, zeroline=False, showticklabels=False),
        margin=dict(l=20, r=20, t=60, b=20),
        legend=dict(
            itemsizing="constant",
            bgcolor="rgba(255,255,255,0.9)",
            bordercolor="#CCCCCC",
            borderwidth=1,
        ),
    )
    return fig


def lobbying_spend_by_client(lobbying_df: pd.DataFrame) -> go.Figure:
    """Bar chart of lobbying spend by client."""
    if lobbying_df is None or lobbying_df.empty:
        return _empty_figure("No lobbying data available")

    agg = (
        lobbying_df.groupby("client")["amount_spent"]
        .sum()
        .reset_index()
        .sort_values("amount_spent", ascending=True)
        .tail(10)
    )

    fig = px.bar(
        agg,
        x="amount_spent",
        y="client",
        orientation="h",
        title="💼 Lobbying Spend by Corporate Client",
        labels={"amount_spent": "Total Lobbying Spend ($)", "client": "Client"},
        color="amount_spent",
        color_continuous_scale=[[0, "#F5E6CC"], [1, "#C4122F"]],
        text=agg["amount_spent"].apply(format_currency),
    )
    fig.update_traces(textposition="outside")
    fig.update_layout(
        coloraxis_showscale=False,
        plot_bgcolor="white",
        paper_bgcolor="white",
        height=420,
        margin=dict(l=20, r=80, t=50, b=20),
    )
    return fig


# ── Anomaly Chart ─────────────────────────────────────────────────────────────

def anomaly_severity_chart(anomalies: list) -> go.Figure:
    """Donut chart of anomaly severity breakdown."""
    if not anomalies:
        return _empty_figure("No anomalies detected")

    from collections import Counter
    counts = Counter(a["severity"] for a in anomalies)
    labels = list(counts.keys())
    values = list(counts.values())

    color_map = {"HIGH": "#C4122F", "MEDIUM": "#F5A800", "INFO": "#4CAF50", "LOW": "#1B6DBE"}
    colors = [color_map.get(l, "#888") for l in labels]

    fig = go.Figure(go.Pie(
        labels=labels,
        values=values,
        hole=0.5,
        marker_colors=colors,
        textinfo="label+value",
    ))
    fig.update_layout(
        title="🚨 Anomaly Severity Breakdown",
        paper_bgcolor="white",
        height=320,
        margin=dict(l=20, r=20, t=50, b=20),
        showlegend=True,
    )
    return fig


# ── Helpers ───────────────────────────────────────────────────────────────────

def _empty_figure(message: str) -> go.Figure:
    fig = go.Figure()
    fig.add_annotation(
        text=message,
        xref="paper", yref="paper",
        x=0.5, y=0.5,
        showarrow=False,
        font=dict(size=14, color="#888"),
    )
    fig.update_layout(
        plot_bgcolor="white",
        paper_bgcolor="white",
        xaxis=dict(showgrid=False, zeroline=False, showticklabels=False),
        yaxis=dict(showgrid=False, zeroline=False, showticklabels=False),
        height=300,
    )
    return fig
