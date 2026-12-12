"""Clean 4-Card Operational Summary Strip for Tonoplast."""

from __future__ import annotations

import streamlit as st

from tonoplast.app.theme import (
    COLOR_DANGER,
    format_currency,
    summarize_workspace_metrics,
)
from tonoplast.engine import TonoplastClient


def render_kpi_header(marts: dict, client: TonoplastClient) -> None:
    """Renders 4 high-clarity operational summary cards without truncated titles or synthetic multipliers."""
    stats = summarize_workspace_metrics(marts, client)
    total_asns = stats["total_asns"]
    flagged_cnt = stats["flagged_count"]
    action_cnt = stats["action_required_count"]
    sched_units = stats["scheduled_units"]
    sched_val = stats["scheduled_value"]
    total_lines = stats["total_lines"]
    line_label = f"{total_lines} Line{'s' if total_lines != 1 else ''}"
    net_risk_val = stats["actual_net_risk_val"]
    deficit_parts = stats["deficit_parts_count"]
    deficit_lines = stats["deficit_lines_count"]
    phantom_val = stats["phantom_val"]
    phantom_units = stats["phantom_units"]

    st.markdown("<div style='margin-top: 0.65rem; margin-bottom: 0.35rem;'></div>", unsafe_allow_html=True)

    if net_risk_val > 0:
        st.markdown(
            f"""
            <style>
            [data-testid="stHorizontalBlock"]:has([data-testid="stMetric"]) > [data-testid="column"]:nth-child(3) [data-testid="stMetric"] {{
                background-color: #FDF5F5 !important;
                border: 1px solid #F0CACA !important;
            }}
            [data-testid="stHorizontalBlock"]:has([data-testid="stMetric"]) > [data-testid="column"]:nth-child(3) [data-testid="stMetricValue"] {{
                color: {COLOR_DANGER} !important;
            }}
            </style>
            """,
            unsafe_allow_html=True,
        )

    c1, c2, c3, c4 = st.columns(4)
    c1.metric(
        "Dispatches Flagged",
        f"{flagged_cnt:,}",
        f"{action_cnt} Action Needed • {total_asns:,} Total",
    )
    c2.metric(
        "Scheduled Output",
        format_currency(sched_val),
        f"{sched_units:,} Units ({line_label})",
    )
    c3.metric(
        "Confirmed Exposure",
        format_currency(net_risk_val),
        (
            f"{deficit_parts} Shortage{'s' if deficit_parts != 1 else ''} • {deficit_lines} Line{'s' if deficit_lines != 1 else ''}"
            if deficit_parts > 0
            else "No Active Shortages"
        ),
        delta_color="inverse" if net_risk_val > 0 else "off",
    )
    c4.metric(
        "Phantom Variance",
        format_currency(phantom_val),
        f"{phantom_units:,} Unpickable Units",
        delta_color="inverse" if phantom_units > 0 else "off",
    )
