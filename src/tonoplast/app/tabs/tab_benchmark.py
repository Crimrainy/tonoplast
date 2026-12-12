"""Tab 4: High-Scale Stress Benchmark (500 to 10,000 Rows)."""

from __future__ import annotations

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from tonoplast.app.theme import (
    COLOR_CHART_ACCENT,
    COLOR_CHART_PRIMARY,
    COLOR_CHART_SECONDARY,
    COLOR_TEXT_PRIMARY,
    COLOR_TEXT_SECONDARY,
    apply_tonoplast_theme,
)
from tonoplast.benchmarks.scale_benchmark import (
    get_verified_scale_benchmark,
    run_million_row_stress_benchmark,
    run_scale_benchmark,
)
from tonoplast.engine import TonoplastClient, domain_config


def render_scale_benchmark_tab(client: TonoplastClient, marts: dict) -> None:
    """Tab 4: High-Scale Stress Benchmark (500 to 10,000 Rows)."""
    st.subheader("High-Scale Stress Benchmark: DuckDB Columnar SQL vs. Row-by-Row Python ETL")
    st.caption(
        "Measures pure CPU wall-clock times comparing DuckDB set-based columnar execution "
        "with in-process Python harmonization UDFs against a standard indexed row-by-row Python ETL pipeline."
    )

    col_c1, col_c2 = st.columns([2, 1])
    with col_c1:
        sim_penalty = st.checkbox(
            "Optional: Add Modeled Remote RPC Hop Overhead (+0.45 ms/row) on top of measured CPU time",
            value=st.session_state.get("bench_include_penalty", False),
            help="Adds a modeled 0.45 ms/row remote RPC penalty to contrast in-process execution against external network lookups.",
            key="cb_bench_penalty",
        )
        st.session_state["bench_include_penalty"] = sim_penalty

    with col_c2:
        penalty_val = 0.45 if sim_penalty else 0.0
        run_live = st.button("⚡ Run Live Scale Benchmark (500 to 10k Rows)", use_container_width=True)

    if run_live:
        with st.spinner("Executing multi-tier DuckDB benchmark across 500, 2,500, 5,000, and 10,000 rows..."):
            bench_results = run_scale_benchmark(
                scales=[500, 2500, 5000, 10000],
                network_hop_penalty_ms=penalty_val,
                client=client,
            )
            st.session_state["live_bench_results"] = bench_results
    elif "live_bench_results" in st.session_state and not sim_penalty:
        bench_results = st.session_state["live_bench_results"]
    else:
        bench_results = get_verified_scale_benchmark(network_hop_penalty_ms=penalty_val, client=client, force_rerun=False)

    rows_data = bench_results["results_table"]
    df_bench = pd.DataFrame(rows_data)
    peak_speedup = float(bench_results["peak_speedup_factor"])
    peak_tp = float(bench_results["peak_columnar_throughput"])
    row_10k = [r for r in rows_data if r["batch_rows"] == 10000][0]

    st.markdown(
        f"""
        <div style="background-color: #E8F2E5; border: 1px solid #C6DBC3; border-left: 4px solid #2F6B4F; border-radius: 6px; padding: 8px 14px; margin-top: 10px; font-size: 0.80rem; color: #26332C;">
            ⚡ <b>Columnar Engine Active</b>: DuckDB Embedded SQL (Schema: <code>{client.schema}</code>) — Vectorized execution with zero network serialization tax.
        </div>
        """,
        unsafe_allow_html=True,
    )

    st.markdown("<div style='margin-top: 10px;'></div>", unsafe_allow_html=True)
    k1, k2, k3, k4 = st.columns(4)
    k1.metric("Peak Throughput Speedup", f"{peak_speedup:.1f}x Faster", "At 10,000 Inbound Rows")
    k2.metric(
        "Peak Columnar Throughput",
        f"{peak_tp:,.0f} Rows/Sec",
        f"vs {row_10k['legacy_throughput_rows_sec']:,.0f} Rows/Sec (Python ETL)",
    )
    k3.metric(
        "10k Columnar Latency",
        f"{row_10k['columnar_latency_ms']:.1f} ms",
        f"-{row_10k['latency_reduction_pct']:.1f}% vs {row_10k['legacy_latency_ms']:,.0f} ms Python ETL",
        delta_color="inverse",
    )
    k4.metric("Network Serialization", "0 Network Hops", "In-process columnar RAM vs remote ETL")

    st.markdown("<div style='margin-top: 1.5rem;'></div>", unsafe_allow_html=True)
    col_chart1, col_chart2 = st.columns(2)

    with col_chart1:
        st.markdown(
            f"""
            <div style="font-weight: 700; font-size: 0.92rem; color: {COLOR_TEXT_PRIMARY}; margin-bottom: 2px;">
                Execution Latency Scaling Curve (Lower is Better)
            </div>
            <div style="font-size: 0.76rem; color: {COLOR_TEXT_SECONDARY}; margin-bottom: 8px;">
                DuckDB columnar pipeline vs indexed Python ETL pipeline latency
            </div>
            """,
            unsafe_allow_html=True,
        )

        fig_lat = go.Figure()
        fig_lat.add_trace(
            go.Scatter(
                x=df_bench["batch_rows"],
                y=df_bench["columnar_latency_ms"],
                mode="lines+markers",
                name="DuckDB Columnar SQL",
                line=dict(color=COLOR_CHART_PRIMARY, width=3),
                marker=dict(size=8),
            )
        )
        fig_lat.add_trace(
            go.Scatter(
                x=df_bench["batch_rows"],
                y=df_bench["legacy_latency_ms"],
                mode="lines+markers",
                name="Indexed Python ETL Total",
                line=dict(color=COLOR_CHART_ACCENT, width=3, dash="solid"),
                marker=dict(size=8),
            )
        )
        if sim_penalty:
            fig_lat.add_trace(
                go.Scatter(
                    x=df_bench["batch_rows"],
                    y=df_bench["legacy_cpu_ms"],
                    mode="lines+markers",
                    name="Indexed Python ETL Pure CPU",
                    line=dict(color=COLOR_CHART_SECONDARY, width=2, dash="dot"),
                    marker=dict(size=6),
                )
            )
        fig_lat = apply_tonoplast_theme(fig_lat, height=380)
        fig_lat.update_layout(
            margin=dict(l=36, r=16, t=28, b=45),
            legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1.0, font=dict(size=10, color=COLOR_TEXT_SECONDARY)),
            xaxis_title="Inbound Stream Scale (Rows)",
            yaxis_title="Execution Latency (ms)",
        )
        st.plotly_chart(fig_lat, use_container_width=True)

    with col_chart2:
        st.markdown(
            f"""
            <div style="font-weight: 700; font-size: 0.92rem; color: {COLOR_TEXT_PRIMARY}; margin-bottom: 2px;">
                Throughput &amp; Speedup Multiplier (Higher is Better)
            </div>
            <div style="font-size: 0.76rem; color: {COLOR_TEXT_SECONDARY}; margin-bottom: 8px;">
                Measured rows/second throughput and relative columnar acceleration factor
            </div>
            """,
            unsafe_allow_html=True,
        )

        fig_tp = go.Figure()
        fig_tp.add_trace(
            go.Bar(
                x=df_bench["batch_rows"].astype(str) + " Rows",
                y=df_bench["columnar_throughput_rows_sec"],
                name="DuckDB Columnar Throughput",
                marker_color=COLOR_CHART_PRIMARY,
                yaxis="y",
            )
        )
        fig_tp.add_trace(
            go.Bar(
                x=df_bench["batch_rows"].astype(str) + " Rows",
                y=df_bench["legacy_throughput_rows_sec"],
                name="Python ETL Throughput",
                marker_color=COLOR_CHART_SECONDARY,
                yaxis="y",
            )
        )
        fig_tp.add_trace(
            go.Scatter(
                x=df_bench["batch_rows"].astype(str) + " Rows",
                y=df_bench["speedup_factor"],
                name="Speedup Factor",
                mode="lines+markers+text",
                text=[f"{s:.1f}x" for s in df_bench["speedup_factor"]],
                textposition="top center",
                line=dict(color=COLOR_CHART_ACCENT, width=2),
                marker=dict(size=7, color=COLOR_CHART_ACCENT),
                yaxis="y2",
            )
        )
        fig_tp = apply_tonoplast_theme(fig_tp, height=380)
        fig_tp.update_layout(
            margin=dict(l=36, r=36, t=28, b=45),
            legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1.0, font=dict(size=10, color=COLOR_TEXT_SECONDARY)),
            xaxis_title="Inbound Batch Size Tier",
            yaxis=dict(title="Throughput (Rows/s)"),
            yaxis2=dict(title="Speedup (X)", overlaying="y", side="right", showgrid=False),
            barmode="group",
        )
        st.plotly_chart(fig_tp, use_container_width=True)

    st.markdown("<div style='margin-top: 1.5rem;'></div>", unsafe_allow_html=True)
    st.subheader("Multi-Tier High-Scale Stress Benchmark Audit Ledger")
    display_table = pd.DataFrame(
        {
            "Batch Scale": [f"{r['batch_rows']:,} Rows" for r in rows_data],
            "Columnar Latency": [f"{r['columnar_latency_ms']:.1f} ms" for r in rows_data],
            "Python ETL Latency": [f"{r['legacy_latency_ms']:,.1f} ms" for r in rows_data],
            "Latency Saved": [f"{r['latency_reduction_pct']:.1f}%" for r in rows_data],
            "Measured Speedup": [f"{r['speedup_factor']:.1f}x" for r in rows_data],
            "Columnar Throughput": [f"{r['columnar_throughput_rows_sec']:,.0f} rows/s" for r in rows_data],
            "Python ETL Throughput": [f"{r['legacy_throughput_rows_sec']:,.0f} rows/s" for r in rows_data],
            "Execution Engine": [r["engine_name"] for r in rows_data],
        }
    )
    st.dataframe(display_table, use_container_width=True, hide_index=True)

    st.markdown("<div style='margin-top: 1.5rem;'></div>", unsafe_allow_html=True)
    st.subheader("🚀 1,000,000-Row In-Process Vectorized SQL Benchmark")
    st.caption(
        "Generates and aggregates 10,000, 100,000, and 1,000,000 rows directly inside DuckDB via GENERATE_SERIES with zero external transfer."
    )

    if st.button("⚡ Run Live 1M-Row DuckDB Query Benchmark", use_container_width=False):
        with st.spinner("Running 1M-row aggregation inside DuckDB..."):
            st.session_state["live_1m_benchmark"] = run_million_row_stress_benchmark(client=client)

    million_res = st.session_state.get("live_1m_benchmark") or run_million_row_stress_benchmark(client=client)
    m_data = million_res["results"]
    m_df = pd.DataFrame(m_data)

    mk1, mk2, mk3, mk4 = st.columns(4)
    mk1.metric("1M Row SQL Latency", f"{m_df.iloc[-1]['columnar_latency_ms']:.2f} ms", "Pure Vectorized Execution")
    mk2.metric("1M Row Throughput", f"{m_df.iloc[-1]['columnar_throughput_rows_sec']:,.0f} rows/s", "Parallel SIMD Vectorization")
    mk3.metric("Network Egress", "0.0 MB", "In-Process Zero Data Copy")
    mk4.metric("Avoided External Transfer", f"{m_df.iloc[-1]['external_etl_network_transit_sec']:.3f} s", f"{m_df.iloc[-1]['external_etl_network_egress_mb']:.1f} MB payload avoided")

    m_table = pd.DataFrame(
        {
            "Scale Tier": [f"{r['scale_tier_rows']:,} Rows" for r in m_data],
            "DuckDB Latency": [f"{r['columnar_latency_ms']:.2f} ms" for r in m_data],
            "Vectorized Throughput": [f"{r['columnar_throughput_rows_sec']:,.0f} rows/s" for r in m_data],
            "In-Process Egress": [f"{r['in_process_egress_mb']:.1f} MB" for r in m_data],
            "External ETL Egress": [f"{r['external_etl_network_egress_mb']:.1f} MB" for r in m_data],
            "Avoided Socket Transit": [f"{r['external_etl_network_transit_sec']:.3f} s" for r in m_data],
        }
    )
    st.dataframe(m_table, use_container_width=True, hide_index=True)

    with st.expander("🏛️ Enterprise Data Locality Reference Tiers", expanded=False):
        scale_df = pd.DataFrame(
            [
                {
                    "Operational Scale": tier_name,
                    "Inbound ASN Batch": f"{tier_data['asn_rows']:,} Rows",
                    "ERP Ledger Baseline": f"{tier_data['erp_ledger_rows']:,} Rows",
                    "External ETL Egress": f"{tier_data['network_egress_mb']:.1f} MB (~{tier_data['external_etl_network_sec_1gbps']:.1f}s @ 1 Gbps)",
                    "In-Process Egress": "0.0 MB (Zero Copy)",
                }
                for tier_name, tier_data in domain_config.ENTERPRISE_SCALE_TIERS.items()
            ]
        )
        st.dataframe(scale_df, use_container_width=True, hide_index=True)
