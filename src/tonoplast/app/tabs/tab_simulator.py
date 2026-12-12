"""Tab 4: Operational What-If Supply Disruption & Demand Sensitivity Planner."""

from __future__ import annotations

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from tonoplast.app.theme import (
    COLOR_BORDER,
    COLOR_CHART_ACCENT,
    COLOR_CHART_PRIMARY,
    COLOR_CHART_SECONDARY,
    COLOR_TEXT_PRIMARY,
    COLOR_TEXT_SECONDARY,
    apply_tonoplast_theme,
    currency_scale_unit,
    format_currency,
)
from tonoplast.engine import TonoplastClient


def apply_scenario_preset(delay: int, defect_pct: int, surge_mult: float) -> None:
    """Updates scenario planning sliders cleanly before re-render."""
    st.session_state["sim_version"] = st.session_state.get("sim_version", 0) + 1
    st.session_state["sim_transit_delay"] = int(delay)
    st.session_state["sim_quarantine_rate"] = int(defect_pct)
    st.session_state["sim_demand_surge"] = float(surge_mult)


# Backward-compatible alias for unit tests
apply_chaos_preset = apply_scenario_preset


def render_scenario_simulator_tab(
    client: TonoplastClient,
    marts: dict,
    perspective_mode: str | None = None,
) -> None:
    """Renders Tab 4: Sensitivity Planner modeling transit delays, QA holds, and demand changes."""
    del perspective_mode
    if "sim_version" not in st.session_state:
        st.session_state["sim_version"] = 0
    if "sim_transit_delay" not in st.session_state:
        st.session_state["sim_transit_delay"] = 0
    if "sim_quarantine_rate" not in st.session_state:
        st.session_state["sim_quarantine_rate"] = 0
    if "sim_demand_surge" not in st.session_state:
        st.session_state["sim_demand_surge"] = 1.00

    st.subheader("What-If Sensitivity & Supply Disruption Planner")
    st.caption(
        "Test how inbound transit delays, incoming QA inspection holds, or schedule increases "
        "affect component coverage and stoppage exposure."
    )

    st.markdown(
        f"""
        <div style="font-size: 0.70rem; font-weight: 700; color: {COLOR_TEXT_SECONDARY}; letter-spacing: 0.7px; text-transform: uppercase; margin-top: 4px; margin-bottom: 8px;">
            Scenario Presets
        </div>
        """,
        unsafe_allow_html=True,
    )
    col_b1, col_b2, col_b3, col_b4 = st.columns(4)
    col_b1.button(
        "Baseline Schedule",
        on_click=apply_scenario_preset,
        args=(0, 0, 1.00),
        use_container_width=True,
    )
    col_b2.button(
        "+3d Transit Delay",
        on_click=apply_scenario_preset,
        args=(3, 5, 1.00),
        use_container_width=True,
    )
    col_b3.button(
        "35% QA Inspection Hold",
        on_click=apply_scenario_preset,
        args=(1, 35, 1.00),
        use_container_width=True,
    )
    col_b4.button(
        "1.35x Demand Surge",
        on_click=apply_scenario_preset,
        args=(2, 15, 1.35),
        use_container_width=True,
    )

    st.markdown(
        f"""
        <div style="font-size: 0.70rem; font-weight: 700; color: {COLOR_TEXT_SECONDARY}; letter-spacing: 0.7px; text-transform: uppercase; margin-top: 14px; margin-bottom: 6px;">
            Sensitivity Parameters
        </div>
        """,
        unsafe_allow_html=True,
    )
    col_s1, col_s2, col_s3 = st.columns(3)

    sim_v = st.session_state.get("sim_version", 0)
    cur_delay = int(st.session_state.get("sim_transit_delay", 0))
    cur_quar = int(st.session_state.get("sim_quarantine_rate", 0))
    cur_surge = float(st.session_state.get("sim_demand_surge", 1.00))

    with col_s1:
        sim_delay = st.slider(
            "Inbound Transit Delay (Days)",
            min_value=0,
            max_value=5,
            value=cur_delay,
            step=1,
            key=f"slider_transit_delay_{sim_v}",
        )
        st.session_state["sim_transit_delay"] = sim_delay

    with col_s2:
        sim_quar = st.slider(
            "Incoming QA Hold Rate (%)",
            min_value=0,
            max_value=50,
            value=cur_quar,
            step=5,
            key=f"slider_quarantine_rate_{sim_v}",
        )
        st.session_state["sim_quarantine_rate"] = sim_quar

    with col_s3:
        sim_surge = st.slider(
            "Schedule Demand Multiplier",
            min_value=1.00,
            max_value=1.50,
            value=cur_surge,
            step=0.05,
            format="%.2fx",
            key=f"slider_demand_surge_{sim_v}",
        )
        st.session_state["sim_demand_surge"] = sim_surge

    sim_results = client.compute_simulation_marts(
        transit_delay_days=sim_delay,
        quarantine_defect_pct=float(sim_quar) / 100.0,
        demand_surge_multiplier=float(sim_surge),
    )

    sim_marts = sim_results["simulated"]
    base_marts = sim_results["baseline"]
    sim_roi = sim_marts["financial_roi_mart"]
    base_roi = base_marts["financial_roi_mart"]
    sim_bom = sim_marts["bom_risk_mart"]
    base_bom = base_marts["bom_risk_mart"]

    sim_net = float(sim_roi["net_exposure"])
    delta_net = float(sim_results["delta_net_exposure"])
    sim_exp = float(sim_roi["total_stoppage_exposure"])
    delta_exp = float(sim_results["delta_total_exposure"])

    def _min_hrs(df: pd.DataFrame) -> float:
        if len(df) == 0 or "hours_to_starvation_harmonized" not in df.columns:
            return 48.0
        vals = pd.to_numeric(df["hours_to_starvation_harmonized"], errors="coerce").dropna()
        return float(vals.min()) if len(vals) > 0 else 48.0

    base_min_hrs = _min_hrs(base_bom)
    sim_min_hrs = _min_hrs(sim_bom)
    delta_hrs = round(sim_min_hrs - base_min_hrs, 1)

    base_short_count = int((base_bom["true_net_deficit_qty"] > 0).sum()) if len(base_bom) > 0 else 0
    sim_short_count = int((sim_bom["true_net_deficit_qty"] > 0).sum()) if len(sim_bom) > 0 else 0
    delta_short = sim_short_count - base_short_count

    m1, m2, m3, m4 = st.columns(4)
    m1.metric(
        "Simulated Net Exposure",
        format_currency(sim_net),
        f"+{format_currency(delta_net)} vs Baseline" if delta_net > 0 else f"Baseline ({format_currency(base_roi['net_exposure'])})",
        delta_color="inverse" if delta_net > 0 else "off",
    )
    m2.metric(
        "Total Stoppage Exposure",
        format_currency(sim_exp),
        f"+{format_currency(delta_exp)} vs Baseline" if delta_exp > 0 else f"Baseline ({format_currency(base_roi['total_stoppage_exposure'])})",
        delta_color="inverse" if delta_exp > 0 else "off",
    )
    m3.metric(
        "Shortest Coverage",
        f"{sim_min_hrs:.1f} Hours",
        f"{delta_hrs:+.1f} hrs change" if delta_hrs != 0 else f"Baseline ({base_min_hrs:.1f}h)",
        delta_color="inverse" if delta_hrs < 0 else "off",
    )
    m4.metric(
        "Components in Deficit",
        f"{sim_short_count} of {len(sim_bom)}",
        f"+{delta_short} additional" if delta_short > 0 else f"Baseline ({base_short_count})",
        delta_color="inverse" if delta_short > 0 else "off",
    )

    if len(base_bom) == 0 or len(sim_bom) == 0:
        st.info(
            "Upload `ITEM_MASTER`, `BILL_OF_MATERIALS`, and `PRODUCTION_SCHEDULES` in **Tab 3 (Import & Templates)** "
            "to model scenario impact across assembly lines."
        )
        return

    st.markdown("<div style='margin-top: 1.15rem;'></div>", unsafe_allow_html=True)
    col_v1, col_v2 = st.columns([1, 1])

    with col_v1:
        st.markdown(
            f"""
            <div style="font-weight: 700; font-size: 0.90rem; color: {COLOR_TEXT_PRIMARY}; margin-bottom: 2px;">
                Component Coverage Hours (Baseline vs Scenario)
            </div>
            <div style="font-size: 0.76rem; color: {COLOR_TEXT_SECONDARY}; margin-bottom: 8px;">
                Projected buffer hours before line shortfall under current parameters
            </div>
            """,
            unsafe_allow_html=True,
        )

        merged_bom = base_bom[["assembly_line_id", "component_part_num", "part_description", "hours_to_starvation_harmonized"]].rename(
            columns={"hours_to_starvation_harmonized": "baseline_run_hours"}
        ).merge(
            sim_bom[["assembly_line_id", "component_part_num", "hours_to_starvation_harmonized"]].rename(
                columns={"hours_to_starvation_harmonized": "simulated_run_hours"}
            ),
            on=["assembly_line_id", "component_part_num"],
        )

        fig_horizon = go.Figure()
        fig_horizon.add_trace(
            go.Bar(
                x=merged_bom["component_part_num"],
                y=merged_bom["baseline_run_hours"],
                name="Baseline",
                marker_color=COLOR_CHART_SECONDARY,
            )
        )
        fig_horizon.add_trace(
            go.Bar(
                x=merged_bom["component_part_num"],
                y=merged_bom["simulated_run_hours"],
                name="Scenario",
                marker_color=COLOR_CHART_PRIMARY,
            )
        )
        fig_horizon.add_hline(
            y=48.0,
            line_dash="dash",
            line_color=COLOR_CHART_ACCENT,
            annotation_text=" 48h Target",
            annotation_position="top right",
            annotation_font=dict(size=9.5, color=COLOR_CHART_ACCENT),
        )
        fig_horizon = apply_tonoplast_theme(fig_horizon, height=370)
        fig_horizon.update_layout(
            barmode="group",
            margin=dict(l=36, r=16, t=24, b=85),
            xaxis=dict(tickangle=-45, tickfont=dict(size=9, color=COLOR_TEXT_SECONDARY), title=None),
            yaxis=dict(title=dict(text="Coverage Hours", font=dict(size=10, color=COLOR_TEXT_SECONDARY))),
        )
        st.plotly_chart(fig_horizon, use_container_width=True)

    with col_v2:
        st.markdown(
            f"""
            <div style="font-weight: 700; font-size: 0.90rem; color: {COLOR_TEXT_PRIMARY}; margin-bottom: 2px;">
                Exposure Attribution Waterfall
            </div>
            <div style="font-size: 0.76rem; color: {COLOR_TEXT_SECONDARY}; margin-bottom: 8px;">
                Sequential contribution from baseline deficit to modeled shock
            </div>
            """,
            unsafe_allow_html=True,
        )

        wf_data = sim_results["waterfall_data"]
        label_map = {
            "1. Baseline True Shortage": "1. Baseline",
            "2. Logistics Transit Drift": "2. Transit<br>Delay",
            "3. Quarantine Defect Spike": "3. QA Hold<br>Spike",
            "4. Surge Output Demand": "4. Demand<br>Surge",
            "Total Simulated Exposure": "Scenario<br>Total",
        }
        unit_suffix, divisor, sym = currency_scale_unit()
        sym_prefix = f"{sym} " if any(ch.isalpha() for ch in sym) else sym
        stages = [label_map.get(d["Stage"], d["Stage"]) for d in wf_data]
        amounts = [d["Amount"] for d in wf_data]
        amounts_scaled = [round(a / divisor, 2) for a in amounts]
        measures = [d["Type"] for d in wf_data]

        text_amounts = [
            format_currency(a) if (abs(a) > 1000 or measures[i] == "total") else ""
            for i, a in enumerate(amounts)
        ]

        fig_wf = go.Figure(
            go.Waterfall(
                name="Attribution",
                orientation="v",
                measure=measures,
                x=stages,
                textposition="outside",
                text=text_amounts,
                y=amounts_scaled,
                cliponaxis=False,
                textfont=dict(size=10, color=COLOR_TEXT_PRIMARY),
                connector={"line": {"color": COLOR_BORDER, "width": 1.5, "dash": "dot"}},
                decreasing={"marker": {"color": COLOR_CHART_PRIMARY}},
                increasing={"marker": {"color": COLOR_CHART_ACCENT}},
                totals={"marker": {"color": "#1E4D38"}},
            )
        )
        fig_wf = apply_tonoplast_theme(fig_wf, height=370)
        max_scaled = max(amounts_scaled) if amounts_scaled else 6.0
        fig_wf.update_layout(
            margin=dict(l=44, r=16, t=24, b=60),
            xaxis=dict(tickangle=0, tickfont=dict(size=9.5, color=COLOR_TEXT_SECONDARY), title=None),
            yaxis=dict(
                title=dict(text=f"Exposure ({sym} {unit_suffix})", font=dict(size=10, color=COLOR_TEXT_SECONDARY)),
                ticksuffix=f" {unit_suffix}",
                tickprefix=sym_prefix,
                range=[0, max(max_scaled * 1.25, 6.0)],
            ),
        )
        st.plotly_chart(fig_wf, use_container_width=True)

    st.subheader("Scenario Line-Item Impact")
    sim_display_df = sim_bom.merge(
        base_bom[["assembly_line_id", "component_part_num", "hours_to_starvation_harmonized"]].rename(
            columns={"hours_to_starvation_harmonized": "base_hrs_to_stop"}
        ),
        on=["assembly_line_id", "component_part_num"],
    )

    def _recommended_step(row: pd.Series) -> str:
        deficit = float(row["true_net_deficit_qty"])
        hrs = float(row["hours_to_starvation_harmonized"])
        if deficit <= 0:
            return "Covered"
        if hrs < 12.0:
            return "Immediate Expedite / Reallocate"
        if hrs < 24.0:
            return "Expedite Next Shift"
        return "Monitor / Split PO"

    table_data = pd.DataFrame(
        {
            "Assembly Line": sim_display_df["assembly_line_id"],
            "Component SKU": sim_display_df["component_part_num"],
            "Description": sim_display_df["part_description"],
            "Baseline Coverage": sim_display_df["base_hrs_to_stop"].apply(lambda v: f"{v:.1f}h"),
            "Scenario Coverage": sim_display_df["hours_to_starvation_harmonized"].apply(lambda v: f"{v:.1f}h"),
            "Deficit Qty": sim_display_df["true_net_deficit_qty"].apply(lambda v: f"{v:,.1f}" if v > 0 else "0"),
            "Net Exposure": sim_display_df["revenue_at_risk_net"].apply(format_currency),
            "Downtime Exposure": sim_display_df["plant_idle_cost"].apply(format_currency),
            "Action": sim_display_df.apply(_recommended_step, axis=1),
        }
    )
    st.dataframe(table_data, use_container_width=True, hide_index=True)
