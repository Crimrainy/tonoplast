"""Executive KPI Header & Business Defense Component."""

from __future__ import annotations

import pandas as pd
import streamlit as st

from tonoplast.app.theme import (
    COLOR_BORDER,
    COLOR_BRAND_PRIMARY,
    COLOR_BRAND_SOFT,
    COLOR_DANGER,
    COLOR_SURFACE,
    COLOR_TEXT_PRIMARY,
    COLOR_TEXT_SECONDARY,
    format_currency,
    summarize_workspace_metrics,
)
from tonoplast.engine import TonoplastClient


def render_kpi_header(
    marts: dict,
    client: TonoplastClient,
    perspective_mode: str = "TONOPLAST_ACTIVE",
) -> None:
    """Renders the top 5 operational KPI metrics cards and boardroom business defense strip

    dynamically adjusted to the active executive perspective mode:
    - TRADITIONAL_ERP: Authentic legacy metrics (No 'Cleared Exposure' and No 'Phantom Inventory').
    - TONOPLAST_ACTIVE: In-DB Harmonized metrics with Cleared Exposure, True Shortage, and Phantom Stock.
    """
    is_tonoplast = (perspective_mode == "TONOPLAST_ACTIVE")
    stats = summarize_workspace_metrics(marts, client)
    sched_units_total = stats["scheduled_units"]
    total_scheduled_val = stats["scheduled_value"]
    line_count = stats["total_lines"]
    line_label = f"{line_count} Line{'s' if line_count != 1 else ''}"
    legacy_risk_val = stats["legacy_risk_val"]
    actual_net_risk_val = stats["actual_net_risk_val"]
    actual_cleared_val = stats["cleared_val"]
    phantom_val = stats["phantom_val"]
    phantom_units = stats["phantom_units"]
    quarantined_cnt = stats["quarantined_count"]
    deficit_parts = stats["deficit_parts_count"]
    deficit_lines = stats["deficit_lines_count"]
    lines_legacy_risk = stats["lines_legacy_at_risk"]
    earliest_legacy_hrs = stats["earliest_legacy_hrs"]
    panic_freight_val = stats["legacy_panic_freight_val"]

    st.markdown("<div style='margin-top: 1.0rem; margin-bottom: 0.5rem;'></div>", unsafe_allow_html=True)
    c1, c2, c3, c4, c5 = st.columns(5)

    if is_tonoplast:
        # Dynamic CSS injection for Tonoplast Mode
        card_styles = f"""
        <style>
        /* Card 3: Cleared in RAM (Green - Positive Cleared Outcome) */
        [data-testid="stHorizontalBlock"]:has([data-testid="stMetric"]) > [data-testid="column"]:nth-child(3) [data-testid="stMetric"] {{
            background-color: {COLOR_BRAND_SOFT} !important;
            border: 1px solid #C6DBC3 !important;
        }}
        [data-testid="stHorizontalBlock"]:has([data-testid="stMetric"]) > [data-testid="column"]:nth-child(3) [data-testid="stMetricValue"] {{
            color: {COLOR_BRAND_PRIMARY} !important;
        }}

        /* Card 4: True Net Shortage (Red - Confirmed Operational Deficit) */
        [data-testid="stHorizontalBlock"]:has([data-testid="stMetric"]) > [data-testid="column"]:nth-child(4) [data-testid="stMetric"] {{
            background-color: #FDF4F4 !important;
            border: 1px solid #F5C6C6 !important;
        }}
        [data-testid="stHorizontalBlock"]:has([data-testid="stMetric"]) > [data-testid="column"]:nth-child(4) [data-testid="stMetricValue"] {{
            color: {COLOR_DANGER} !important;
        }}
        </style>
        """
        st.markdown(card_styles, unsafe_allow_html=True)

        net_sub = (
            f"{deficit_parts} Actionable Deficit{'s' if deficit_parts != 1 else ''} ({deficit_lines} Line{'s' if deficit_lines != 1 else ''})"
            if deficit_parts > 0
            else "No Active Shortages"
        )
        c1.metric(
            "Scheduled Output",
            format_currency(total_scheduled_val),
            f"{sched_units_total:,} Units ({line_label})",
        )
        c2.metric(
            "Legacy Blind Spots",
            format_currency(legacy_risk_val),
            f"{quarantined_cnt} Quarantined ASN{'s' if quarantined_cnt != 1 else ''}",
            delta_color="inverse",
        )
        c3.metric(
            "Cleared in RAM",
            format_currency(actual_cleared_val),
            "↗ Harmonized by In-DB UDFs",
        )
        c4.metric(
            "True Net Shortage",
            format_currency(actual_net_risk_val),
            net_sub,
            delta_color="inverse",
        )
        c5.metric(
            "Phantom Stock Isolated",
            format_currency(phantom_val),
            f"{phantom_units:,} Unpickable Units",
            delta_color="inverse",
        )

        roi = marts.get("financial_roi_mart", {})
        if roi:
            bench_freight = (
                roi.get("benchmark_freight_inr", 0.0)
                if float(roi.get("total_idle_loss_inr", 0.0)) > 0
                else 0.0
            )
            st.markdown(
                f"""
                <div style="background-color: {COLOR_SURFACE}; border-left: 4px solid {COLOR_BRAND_PRIMARY}; border-top: 1px solid {COLOR_BORDER}; border-right: 1px solid {COLOR_BORDER}; border-bottom: 1px solid {COLOR_BORDER}; padding: 9px 18px; border-radius: 9px; margin-top: 14px; margin-bottom: 18px; display: flex; align-items: center; justify-content: space-between; flex-wrap: wrap; gap: 10px; font-size: 0.78rem; box-shadow: 0 1px 3px rgba(24, 61, 50, 0.03);">
                    <span style="font-weight: 700; color: {COLOR_BRAND_PRIMARY}; letter-spacing: 0.6px; font-size: 0.72rem;">BUSINESS DEFENSE &amp; ROI (TONOPLAST IN-DB ACTIVE GUARD)</span>
                    <span style="color: {COLOR_TEXT_SECONDARY};">Total Stoppage Exposure: <b style="color: {COLOR_DANGER}; font-size: 0.82rem;">{format_currency(roi.get('total_stoppage_exposure_inr', 0))}</b></span>
                    <span style="color: {COLOR_TEXT_SECONDARY};">Emergency Freight: <b style="color: {COLOR_TEXT_PRIMARY};">{format_currency(bench_freight)}</b></span>
                    <span style="color: {COLOR_TEXT_SECONDARY};">Executive ROI: <b style="color: {COLOR_BRAND_PRIMARY}; font-size: 0.90rem;">{roi.get('headline_roi_x', 0):,.0f}x</b></span>
                    <span style="color: {COLOR_TEXT_SECONDARY};">Avoided Panic Freight: <b style="color: {COLOR_BRAND_PRIMARY}; font-weight: 700;">{format_currency(roi.get('avoided_panic_freight_inr', 0))}</b></span>
                </div>
                """,
                unsafe_allow_html=True,
            )

    else:
        # Traditional ERP Mode: Authentic Legacy SAP/Oracle Metrics
        # - NO "Cleared Exposure" (Traditional ERP has no concept of in-DB UDF clearing)
        # - NO "Phantom Inventory" (Traditional ERP is completely blind to warehouse bin corruption)
        card_styles = f"""
        <style>
        /* Card 2: Quarantined ASNs (Red - High Defect Alarm) */
        [data-testid="stHorizontalBlock"]:has([data-testid="stMetric"]) > [data-testid="column"]:nth-child(2) [data-testid="stMetric"] {{
            background-color: #FDF4F4 !important;
            border: 1px solid #F5C6C6 !important;
        }}
        [data-testid="stHorizontalBlock"]:has([data-testid="stMetric"]) > [data-testid="column"]:nth-child(2) [data-testid="stMetricValue"] {{
            color: {COLOR_DANGER} !important;
        }}

        /* Card 3: Production Threatened (Red - Emergency Panic) */
        [data-testid="stHorizontalBlock"]:has([data-testid="stMetric"]) > [data-testid="column"]:nth-child(3) [data-testid="stMetric"] {{
            background-color: #FDF4F4 !important;
            border: 1px solid #F5C6C6 !important;
        }}
        [data-testid="stHorizontalBlock"]:has([data-testid="stMetric"]) > [data-testid="column"]:nth-child(3) [data-testid="stMetricValue"] {{
            color: {COLOR_DANGER} !important;
        }}

        /* Card 4: Assembly Lines Halting (Red) */
        [data-testid="stHorizontalBlock"]:has([data-testid="stMetric"]) > [data-testid="column"]:nth-child(4) [data-testid="stMetric"] {{
            background-color: #FDF4F4 !important;
            border: 1px solid #F5C6C6 !important;
        }}
        [data-testid="stHorizontalBlock"]:has([data-testid="stMetric"]) > [data-testid="column"]:nth-child(4) [data-testid="stMetricValue"] {{
            color: {COLOR_DANGER} !important;
        }}

        /* Card 5: Panic Freight Required (Warning Amber) */
        [data-testid="stHorizontalBlock"]:has([data-testid="stMetric"]) > [data-testid="column"]:nth-child(5) [data-testid="stMetric"] {{
            background-color: #FFF8E6 !important;
            border: 1px solid #FFE49E !important;
        }}
        [data-testid="stHorizontalBlock"]:has([data-testid="stMetric"]) > [data-testid="column"]:nth-child(5) [data-testid="stMetricValue"] {{
            color: #A66B20 !important;
        }}
        </style>
        """
        st.markdown(card_styles, unsafe_allow_html=True)

        c1.metric(
            "Scheduled Output",
            format_currency(total_scheduled_val),
            f"{sched_units_total:,} Units ({line_label})",
        )
        c2.metric(
            "Quarantined ASNs",
            f"{quarantined_cnt} Dispatches",
            "REJECTED AT GATE" if quarantined_cnt > 0 else "No Active Rejections",
            delta_color="inverse",
        )
        c3.metric(
            "Production Blocked",
            format_currency(legacy_risk_val),
            f"{quarantined_cnt} Dispatches Dropped (0 Stock)",
            delta_color="inverse",
        )
        c4.metric(
            "Assembly Lines Halting",
            f"{lines_legacy_risk} of {line_count} Lines",
            f"Earliest Halt: {earliest_legacy_hrs:.1f} Hours" if line_count > 0 else "No Scheduled Lines",
            delta_color="inverse",
        )
        c5.metric(
            "Panic Freight Required",
            format_currency(panic_freight_val),
            f"{quarantined_cnt} Emergency Courier Dispatch{'es' if quarantined_cnt != 1 else ''}",
            delta_color="inverse",
        )

        roi = marts.get("financial_roi_mart", {})
        if roi:
            st.markdown(
                f"""
                <div style="background-color: {COLOR_SURFACE}; border-left: 4px solid {COLOR_DANGER}; border-top: 1px solid {COLOR_BORDER}; border-right: 1px solid {COLOR_BORDER}; border-bottom: 1px solid {COLOR_BORDER}; padding: 9px 18px; border-radius: 9px; margin-top: 14px; margin-bottom: 18px; display: flex; align-items: center; justify-content: space-between; flex-wrap: wrap; gap: 10px; font-size: 0.78rem; box-shadow: 0 1px 3px rgba(181, 71, 71, 0.05);">
                    <span style="font-weight: 700; color: {COLOR_DANGER}; letter-spacing: 0.6px; font-size: 0.72rem;">TRADITIONAL ERP PERSPECTIVE: UNMITIGATED LINE-STOP EXPOSURE</span>
                    <span style="color: {COLOR_TEXT_SECONDARY};">Total Stoppage Exposure: <b style="color: {COLOR_DANGER}; font-size: 0.82rem;">{format_currency(roi.get('total_stoppage_exposure_inr', 0))}</b></span>
                    <span style="color: {COLOR_TEXT_SECONDARY};">Emergency Freight Required: <b style="color: {COLOR_DANGER};">{format_currency(panic_freight_val)} ({quarantined_cnt} Couriers)</b></span>
                    <span style="color: {COLOR_TEXT_SECONDARY};">Executive ROI: <b style="color: {COLOR_DANGER}; font-size: 0.90rem;">0x (Unmitigated)</b></span>
                    <span style="color: {COLOR_TEXT_SECONDARY};">Avoided Panic Freight: <b style="color: {COLOR_DANGER}; font-weight: 700;">{format_currency(0.0)} (Zero Saved)</b></span>
                </div>
                """,
                unsafe_allow_html=True,
            )
