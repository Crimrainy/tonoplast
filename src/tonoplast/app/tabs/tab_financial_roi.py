"""Financial ROI & Line-Stop Defense Tab Module for Tonoplast Cockpit."""

from __future__ import annotations

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from tonoplast.app.theme import (
    COLOR_BRAND_PRIMARY,
    COLOR_BRAND_SOFT,
    COLOR_CHART_ACCENT,
    COLOR_CHART_PRIMARY,
    COLOR_CHART_SECONDARY,
    COLOR_DANGER,
    COLOR_TEXT_PRIMARY,
    COLOR_TEXT_SECONDARY,
    COLOR_WARNING,
    apply_tonoplast_theme,
    format_currency,
    summarize_workspace_metrics,
)
from tonoplast.engine import TonoplastClient
from tonoplast.engine.domain_config import EBITDA_MARGIN_RATIO, WorkspaceConfig


def render_financial_roi_tab(
    client: TonoplastClient,
    marts: dict,
    perspective_mode: str = "TONOPLAST_ACTIVE",
) -> None:
    """Render Tab 5: Formulation 3 Boardroom Financial Defense & Line-Stop ROI Engine."""
    is_tonoplast = (perspective_mode == "TONOPLAST_ACTIVE")
    roi = marts.get("financial_roi_mart", {})
    bom_df: pd.DataFrame = marts["bom_risk_mart"].copy()
    triage_df: pd.DataFrame = marts["triage_queue"].copy()
    ws = WorkspaceConfig.from_env()
    stats = summarize_workspace_metrics(marts, client)

    total_exp_val = roi.get("total_stoppage_exposure_inr", 0.0)
    panic_freight_val = stats["legacy_panic_freight_val"]
    avoided_panic_val = roi.get("avoided_panic_freight_inr", 0.0)
    bench_freight_val = (
        roi.get("benchmark_freight_inr", 0.0)
        if float(roi.get("total_idle_loss_inr", 0.0)) > 0
        else 0.0
    )
    quar_cnt = stats["quarantined_count"]
    cleared_non_threat = stats["non_threat_count"]
    lines_legacy_risk = stats["lines_legacy_at_risk"]

    if not is_tonoplast:
        st.markdown(
            f"""
            <div style="background-color: #FDF4F4; border: 1px solid #F5C6C6; border-left: 5px solid {COLOR_DANGER}; border-radius: 9px; padding: 10px 16px; margin-bottom: 14px;">
                <span style="font-weight: 700; color: {COLOR_DANGER}; font-size: 0.82rem;">🚨 TRADITIONAL ERP FINANCIAL EXPOSURE: {format_currency(total_exp_val).upper()} STOPPAGE &amp; {quar_cnt} PANIC FREIGHT RUN(S)</span>
                <div style="font-size: 0.76rem; color: #68756B; margin-top: 2px;">
                    Without in-database harmonization, legacy batch rejections project downtime penalties across {lines_legacy_risk} active line(s) and trigger {format_currency(panic_freight_val)} in unnecessary emergency courier charters.
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )
    else:
        st.markdown(
            f"""
            <div style="background-color: {COLOR_BRAND_SOFT}; border: 1px solid #C6DBC3; border-left: 5px solid {COLOR_BRAND_PRIMARY}; border-radius: 9px; padding: 10px 16px; margin-bottom: 14px;">
                <span style="font-weight: 700; color: {COLOR_BRAND_PRIMARY}; font-size: 0.82rem;">🟢 TONOPLAST FINANCIAL DEFENSE: {roi.get('headline_roi_x', 0):,.0f}× MITIGATION ROI &amp; {format_currency(avoided_panic_val).upper()} SAVED IN WASTED FREIGHT</span>
                <div style="font-size: 0.76rem; color: #68756B; margin-top: 2px;">
                    In-database harmonization dissolves {cleared_non_threat} false-alarm dispatch hold(s) ({format_currency(avoided_panic_val)} avoided waste) and focuses mitigation spend on targeted rescue freight ({format_currency(bench_freight_val)} benchmark).
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    st.subheader("Formulation 3: Boardroom Financial Defense & Line-Stop ROI Engine")
    st.caption(
        "Weighs the penalty of unmitigated plant downtime and unproduced output against low-cost emergency logistics."
    )

    r1, r2, r3, r4 = st.columns(4)
    if is_tonoplast:
        r1.metric(
            "Total Inaction Stoppage Loss",
            format_currency(total_exp_val),
            f"{format_currency(roi.get('net_risk_inr', 0))} Goods + {format_currency(roi.get('total_idle_loss_inr', 0))} Idle",
            delta_color="inverse",
        )
        r2.metric(
            "Emergency Mitigation Freight",
            format_currency(bench_freight_val),
            "Dedicated Hot-Shot Rescue Benchmark",
        )
        r3.metric(
            "Executive Mitigation ROI",
            f"{roi.get('headline_roi_x', 0):,.0f}x Return",
            "Avoided Idle Overhead / Freight",
        )
        r4.metric(
            "Avoided Panic Freight Waste",
            format_currency(avoided_panic_val),
            f"{roi.get('false_alarms_cleared_count', 0)} False Alarms Cleared by UDFs",
        )
    else:
        r1.metric(
            "Total Inaction Stoppage Loss",
            format_currency(total_exp_val),
            f"{lines_legacy_risk} Active Lines Facing Halt",
            delta_color="inverse",
        )
        r2.metric(
            "Emergency Freight Required",
            format_currency(panic_freight_val),
            f"{quar_cnt} Emergency Courier Dispatch{'es' if quar_cnt != 1 else ''}",
            delta_color="inverse",
        )
        r3.metric(
            "Executive Mitigation ROI",
            "0x Return",
            "Unmanaged Stoppage Exposure",
            delta_color="inverse",
        )
        r4.metric(
            "Avoided Panic Freight Waste",
            format_currency(0.0),
            "Zero Saved (Legacy Blind)",
            delta_color="inverse",
        )

    st.markdown("<div style='margin-top: 1.5rem;'></div>", unsafe_allow_html=True)
    st.subheader("Interactive What-If Line-Stop & Logistics Breakeven Simulator")
    st.caption(
        "Adjust hourly downtime penalty and emergency freight tariffs to model plant break-even economics in real-time."
    )

    col_sim1, col_sim2 = st.columns(2)
    with col_sim1:
        sim_burn_rate = st.slider(
            f"Average Assembly Line Idle Burn Rate ({ws.currency_symbol} / Hour):",
            min_value=500_000,
            max_value=2_500_000,
            value=1_050_000,
            step=50_000,
            format=f"{ws.currency_symbol} %d",
        )
    with col_sim2:
        sim_freight_cost = st.slider(
            f"Dedicated Express Hot-Shot Logistics Tariff ({ws.currency_symbol} / Incident):",
            min_value=15_000,
            max_value=150_000,
            value=45_000,
            step=5_000,
            format=f"{ws.currency_symbol} %d",
        )

    # Reactive Calculations
    total_short_downtime_hrs = float(bom_df["downtime_hours_net"].sum())
    sim_idle_loss = total_short_downtime_hrs * sim_burn_rate
    sim_contrib_margin = float(roi.get("contribution_margin_at_risk_inr", float(roi.get("net_risk_inr", 0)) * EBITDA_MARGIN_RATIO))
    sim_unrecoverable_loss = sim_idle_loss + sim_contrib_margin
    sim_idle_roi = (sim_idle_loss - sim_freight_cost) / sim_freight_cost if sim_freight_cost > 0 else 0.0
    sim_cfo_roi = (sim_unrecoverable_loss - sim_freight_cost) / sim_freight_cost if sim_freight_cost > 0 else 0.0
    breakeven_minutes = (sim_freight_cost / sim_burn_rate) * 60.0

    st.markdown(
        f"""
        <div style="background-color: {COLOR_BRAND_SOFT}; border: 1px solid #C6DBC3; border-left: 4px solid {COLOR_BRAND_PRIMARY}; border-radius: 8px; padding: 12px 18px; margin-top: 10px; margin-bottom: 20px; font-size: 0.82rem; line-height: 1.5; color: {COLOR_TEXT_PRIMARY};">
            <strong>CFO-Grade Breakeven Economic Proof:</strong> At <strong>{format_currency(sim_burn_rate)}/hr</strong> line downtime burn, 
            the entire <strong>{format_currency(sim_freight_cost)}</strong> emergency freight dispatch pays for itself in just 
            <strong>{breakeven_minutes:.1f} minutes</strong> of prevented stoppage. Over the 48h horizon, avoiding line halts prevents 
            <strong>{format_currency(sim_idle_loss)}</strong> in direct unrecoverable idle factory overhead (<strong>{sim_idle_roi:,.0f}x ROI</strong>) 
            plus <strong>{format_currency(sim_contrib_margin)}</strong> in protected operating contribution margin (<strong>{sim_cfo_roi:,.0f}x CFO ROI</strong>), 
            while safeguarding <strong>{format_currency(roi.get('net_risk_inr', 0))}</strong> in scheduled output commitments.
        </div>
        """,
        unsafe_allow_html=True,
    )

    st.subheader("Assembly Line Stoppage Loss Breakdown: Finished Goods vs. Idle Labor Burn")

    if len(bom_df) == 0:
        st.info(
            "Upload `ITEM_MASTER`, `BILL_OF_MATERIALS`, and `PRODUCTION_SCHEDULES` in Tab "
            "**6. Data Import & SQL** to populate line-level financial defense breakdown and ROI ledgers."
        )
    else:
        line_rollup = (
            bom_df.groupby("assembly_line_id", as_index=False)
            .agg(
                revenue_at_risk_net_inr=("revenue_at_risk_net_inr", "max"),
                plant_idle_cost_inr=("plant_idle_cost_inr", "max"),
                total_stoppage_exposure_inr=("total_stoppage_exposure_inr", "max"),
                expedited_freight_cost_inr=("expedited_freight_cost_inr", "sum"),
            )
        )

        st.markdown("<div style='margin-top: 1.25rem;'></div>", unsafe_allow_html=True)
        st.markdown(
            f"""
            <div style="font-weight: 700; font-size: 0.92rem; color: {COLOR_TEXT_PRIMARY}; margin-bottom: 2px;">
                Financial Blast Radius by Assembly Line (Inaction Stoppage vs. Freight Intervention)
            </div>
            <div style="font-size: 0.76rem; color: {COLOR_TEXT_SECONDARY}; margin-bottom: 8px;">
                Comparative financial risk: idle plant depreciation, unproduced vehicles, and emergency mitigation freight
            </div>
            """,
            unsafe_allow_html=True,
        )

        fig_fin = go.Figure()
        fig_fin.add_trace(
            go.Bar(
                x=line_rollup["assembly_line_id"],
                y=line_rollup["revenue_at_risk_net_inr"],
                name="Unproduced Vehicle Risk",
                marker_color=COLOR_CHART_ACCENT,
            )
        )
        fig_fin.add_trace(
            go.Bar(
                x=line_rollup["assembly_line_id"],
                y=line_rollup["plant_idle_cost_inr"],
                name="Plant Idle Penalty",
                marker_color=COLOR_CHART_SECONDARY,
            )
        )
        fig_fin.add_trace(
            go.Bar(
                x=line_rollup["assembly_line_id"],
                y=line_rollup["expedited_freight_cost_inr"],
                name="Expedited Freight Cost",
                marker_color=COLOR_CHART_PRIMARY,
            )
        )
        fig_fin = apply_tonoplast_theme(fig_fin, height=380)
        fig_fin.update_layout(
            barmode="stack",
            title=None,
            margin=dict(l=36, r=16, t=28, b=45),
            legend=dict(
                orientation="h",
                yanchor="bottom",
                y=1.02,
                xanchor="right",
                x=1.0,
                font=dict(size=10, color=COLOR_TEXT_SECONDARY),
            ),
            xaxis_title="Assembly Line",
            yaxis_title=f"Financial Exposure ({ws.currency_code})",
        )
        st.plotly_chart(fig_fin, use_container_width=True)

        st.markdown("<div style='margin-top: 1.5rem;'></div>", unsafe_allow_html=True)
        st.subheader("Component Deficit & Emergency Mitigation Allocation Ledger")
        st.caption("Detailed view of components causing active production deficits and their quantitative mitigation ROI.")

        short_comp_df = bom_df[bom_df["true_net_deficit_qty"] > 0].copy()
        display_short = pd.DataFrame(
            {
                "Assembly Line": short_comp_df["assembly_line_id"],
                "Component SKU": short_comp_df["component_part_num"],
                "Description": short_comp_df["part_description"],
                "Net Deficit Qty": short_comp_df["true_net_deficit_qty"],
                "Hours to Stop": short_comp_df["hours_to_starvation_harmonized"],
                "Downtime Penalty": short_comp_df["plant_idle_cost_inr"].apply(format_currency),
                "Unproduced Vehicles": short_comp_df["revenue_at_risk_net_inr"].apply(format_currency),
                "Total Inaction Loss": short_comp_df["total_stoppage_exposure_inr"].apply(format_currency),
                "Expedited Freight": short_comp_df["expedited_freight_cost_inr"].apply(format_currency),
                "Action ROI": short_comp_df["mitigation_roi_ratio"].apply(lambda v: f"{v:,.0f}x"),
            }
        )
        st.dataframe(display_short, use_container_width=True, hide_index=True)

    st.markdown("<div style='margin-top: 1.5rem;'></div>", unsafe_allow_html=True)
    st.subheader("Avoided Panic Freight Ledger (Direct Savings from In-DB UDF Harmonization)")
    st.caption(
        "Shows supplier dispatches that legacy ETL systems quarantined as '0 stock', which would have triggered "
        "costly panic courier dispatches without automated in-database harmonization."
    )

    if len(triage_df) == 0:
        st.caption("No inbound ASN triage events recorded yet.")
    else:
        cleared_asns = triage_df[
            triage_df["operational_verdict"].isin(["FALSE_STARVATION_CLEARED_BY_UDF", "HARMONIZED_BUFFER_RESTORED"])
        ].copy()
        display_cleared = pd.DataFrame(
            {
                "ASN Line ID": cleared_asns["asn_line_id"],
                "PO Number": cleared_asns["po_number_ref"],
                "Supplier": cleared_asns["supplier_name"],
                "Raw Payload Anomaly": cleared_asns["anomaly_type"],
                "UDF Harmonization": cleared_asns["raw_supplier_sku"] + " -> " + cleared_asns["resolved_part_num"],
                "Apparent Legacy Threat": cleared_asns["revenue_at_risk_legacy_inr"].apply(format_currency),
                "Outcome": cleared_asns["operational_verdict"],
                "Avoided Panic Freight": cleared_asns["avoided_panic_freight_inr"].apply(
                    lambda v: f"{format_currency(v)} Saved" if v > 0 else "Buffer Protected"
                ),
            }
        )
        st.dataframe(display_cleared, use_container_width=True, hide_index=True)
