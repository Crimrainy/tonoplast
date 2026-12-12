"""Tab 2: Physical Warehouse True ATP & Multi-Level BOM Shortage Impact."""

from __future__ import annotations

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from tonoplast.app.theme import (
    COLOR_CHART_ACCENT,
    COLOR_CHART_MUTED,
    COLOR_CHART_PRIMARY,
    COLOR_CHART_SECONDARY,
    COLOR_TEXT_PRIMARY,
    COLOR_TEXT_SECONDARY,
    apply_tonoplast_theme,
    format_currency,
    summarize_workspace_metrics,
)


def render_bom_horizon_tab(
    marts: dict,
    perspective_mode: str | None = None,
) -> None:
    """Renders Tab 2: Multi-Level BOM Coverage Horizon and Warehouse True ATP Reconciliation."""
    del perspective_mode
    bom_df: pd.DataFrame = marts["bom_risk_mart"].copy()
    inv_df: pd.DataFrame = marts["inventory_mart"].copy()
    if len(inv_df) > 0 and "phantom_inventory_value" in inv_df.columns:
        inv_df = inv_df.sort_values("phantom_inventory_value", ascending=False)

    stats = summarize_workspace_metrics(marts)
    line_cnt = stats["total_lines"]
    secured_cnt = stats["secured_lines"]
    phantom_units = stats["phantom_units"]
    phantom_val_str = format_currency(stats["phantom_val"])

    st.subheader("BOM Component Coverage Horizon")
    st.caption(
        f"Component inventory plus harmonized inbound receipts vs scheduled production demand "
        f"({secured_cnt} of {line_cnt} assembly lines within horizon buffer)."
    )

    if len(bom_df) == 0:
        st.info(
            "Upload `ITEM_MASTER`, `BILL_OF_MATERIALS`, and `PRODUCTION_SCHEDULES` in **Tab 3 (Import & Templates)** "
            "to compute assembly line coverage horizons and component deficits."
        )
    else:
        bom_df["line_component_label"] = bom_df["assembly_line_id"] + " | " + bom_df["component_part_num"]
        chart_df = bom_df.sort_values("hours_to_starvation_harmonized", ascending=True)

        fig = go.Figure()
        fig.add_trace(
            go.Bar(
                y=chart_df["line_component_label"],
                x=chart_df["hours_to_starvation_harmonized"],
                name="Projected Coverage Hours",
                orientation="h",
                marker_color=[
                    COLOR_CHART_ACCENT if float(v) < 24.0 else COLOR_CHART_PRIMARY
                    for v in chart_df["hours_to_starvation_harmonized"]
                ],
            )
        )
        fig.add_vline(
            x=48.0,
            line_dash="dash",
            line_color=COLOR_CHART_SECONDARY,
            annotation_text="48h Planning Horizon",
            annotation_position="top left",
            annotation_font=dict(size=9.5, color=COLOR_TEXT_SECONDARY),
        )
        fig = apply_tonoplast_theme(fig, height=430)
        fig.update_layout(
            showlegend=False,
            xaxis_title="Projected Coverage Hours (Capped at Planning Horizon)",
            yaxis_title="Assembly Line & Component SKU",
        )
        st.plotly_chart(fig, use_container_width=True)

        def _fmt_bom_status(row: pd.Series) -> str:
            h = float(row["hours_to_starvation_harmonized"])
            deficit = float(row["true_net_deficit_qty"])
            if deficit <= 0 or h >= 48.0:
                return "Covered"
            if h < 16.0:
                return "Critical Deficit"
            return "Shortage Risk"

        bom_table = pd.DataFrame(
            {
                "Status": bom_df.apply(_fmt_bom_status, axis=1),
                "Assembly Line": bom_df["assembly_line_id"],
                "Component SKU": bom_df["component_part_num"],
                "Description": bom_df["part_description"],
                "Gross Required": bom_df["gross_required_qty"].map(lambda x: f"{x:,.1f}"),
                "True Available": bom_df["harmonized_total_available_qty"].map(lambda x: f"{x:,.1f}"),
                "Net Deficit": bom_df["true_net_deficit_qty"].map(lambda x: f"{x:,.1f}"),
                "Coverage Hours": bom_df["hours_to_starvation_harmonized"].map(lambda x: f"{x:.1f}h"),
                "Confirmed Exposure": bom_df["revenue_at_risk_net"].map(format_currency),
            }
        )
        st.dataframe(bom_table, use_container_width=True, hide_index=True)

    st.markdown("<hr style='margin: 1.75rem 0; border: none; border-top: 1px solid #DDE5DC;'>", unsafe_allow_html=True)
    st.subheader("Warehouse True Pickable ATP vs Book Stock")
    st.caption(
        f"Physical warehouse cycle counts minus production allocations and quality holds "
        f"({phantom_units:,} phantom units / {phantom_val_str} ledger variance identified)."
    )

    if len(inv_df) == 0:
        st.info(
            "Upload `ITEM_MASTER` and `WAREHOUSE_INVENTORY_LEDGER` in **Tab 3 (Import & Templates)** "
            "to reconcile True Pickable ATP against ERP book stock."
        )
        return

    rename_map = {
        "true_pickable_atp_qty": "True Pickable ATP",
        "phantom_inventory_qty": "Phantom Variance",
        "allocated_to_prod_qty": "Allocated",
        "quality_hold_qty": "Quality Hold",
    }
    plot_df = inv_df.rename(columns=rename_map)

    fig_inv = px.bar(
        plot_df,
        x="internal_part_num",
        y=list(rename_map.values()),
        labels={"value": "Units (Base UOM)", "internal_part_num": "Component SKU", "variable": "Bucket"},
        color_discrete_map={
            "True Pickable ATP": COLOR_CHART_PRIMARY,
            "Allocated": COLOR_CHART_SECONDARY,
            "Quality Hold": COLOR_CHART_MUTED,
            "Phantom Variance": COLOR_CHART_ACCENT,
        },
        barmode="group",
        height=370,
    )
    fig_inv = apply_tonoplast_theme(fig_inv, height=370)
    fig_inv.update_layout(
        title=None,
        margin=dict(l=36, r=16, t=24, b=85),
        legend=dict(
            orientation="h",
            yanchor="bottom",
            y=1.02,
            xanchor="right",
            x=1.0,
            title=None,
            font=dict(size=10, color=COLOR_TEXT_SECONDARY),
        ),
        xaxis=dict(tickangle=-45, tickfont=dict(size=9, color=COLOR_TEXT_SECONDARY), title=None),
        yaxis=dict(title=dict(text="Units (Base UOM)", font=dict(size=10, color=COLOR_TEXT_SECONDARY))),
    )
    st.plotly_chart(fig_inv, use_container_width=True)

    inv_table = pd.DataFrame(
        {
            "Storage Bin": inv_df["storage_bin_id"],
            "Part Number": inv_df["internal_part_num"],
            "Description": inv_df["part_description"],
            "UOM": inv_df["base_uom"],
            "ERP On-Hand": inv_df["erp_system_on_hand_qty"],
            "WMS Physical": inv_df["wms_physical_counted_qty"],
            "Allocated": inv_df["allocated_to_prod_qty"],
            "Quality Hold": inv_df["quality_hold_qty"],
            "True Pickable ATP": inv_df["true_pickable_atp_qty"],
            "Phantom Qty": inv_df["phantom_inventory_qty"],
            "Phantom Value": inv_df["phantom_inventory_value"].apply(format_currency),
        }
    )
    st.dataframe(inv_table, use_container_width=True, hide_index=True)
