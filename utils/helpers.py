"""Shared helper utilities for CA GovLens."""

import re
import streamlit as st


def format_currency(amount: float) -> str:
    """Format a number as California-style currency string."""
    if amount >= 1_000_000_000:
        return f"${amount / 1_000_000_000:.1f}B"
    if amount >= 1_000_000:
        return f"${amount / 1_000_000:.1f}M"
    if amount >= 1_000:
        return f"${amount / 1_000:.0f}K"
    return f"${amount:,.0f}"


def normalize_bill_number(bill_input: str) -> str:
    """Normalize bill number input (e.g. 'sb123' → 'SB 123')."""
    bill_input = bill_input.strip().upper()
    match = re.match(r"^(AB|SB|ACA|SCA|AJR|SJR|HR|SR)\s*(\d+)$", bill_input)
    if match:
        return f"{match.group(1)} {match.group(2)}"
    return bill_input


def ca_color_palette() -> list[str]:
    """Official California government color palette."""
    return [
        "#003865",  # CA State Blue
        "#C4122F",  # CA State Red/Gold (official red)
        "#F5A800",  # California Gold
        "#1B6DBE",  # Sky Blue
        "#4CAF50",  # Green (parks/nature)
        "#FF7043",  # Orange (alerts)
        "#7B1FA2",  # Purple (analytics)
        "#00897B",  # Teal
    ]


def display_metric_card(label: str, value: str, delta: str = "", color: str = "#003865"):
    """Render a styled metric card using markdown."""
    delta_html = f'<p style="color:{"#C4122F" if delta.startswith("-") else "#4CAF50"};margin:0;font-size:0.85em">{delta}</p>' if delta else ""
    st.markdown(
        f"""
        <div style="background:white;border-left:4px solid {color};border-radius:6px;
                    padding:16px 20px;box-shadow:0 1px 4px rgba(0,0,0,0.08);margin-bottom:8px">
            <p style="color:#666;margin:0;font-size:0.8em;text-transform:uppercase;letter-spacing:0.05em">{label}</p>
            <p style="color:#1A1A2E;margin:4px 0 0;font-size:1.6em;font-weight:700">{value}</p>
            {delta_html}
        </div>
        """,
        unsafe_allow_html=True,
    )
