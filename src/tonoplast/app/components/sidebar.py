"""Sidebar Component with Deep Tonoplast Navigation & Engine Telemetry."""

from __future__ import annotations

from pathlib import Path
import streamlit as st

from tonoplast.engine import TonoplastClient


def render_sidebar(client: TonoplastClient, marts: dict, project_root: Path | None = None) -> None:
    """Renders the sidebar with branding, engine telemetry, and sample dataset actions."""
    if project_root is None:
        project_root = Path(__file__).resolve().parents[4]
    logo_white = project_root / "assets" / "logo_white.png"
    logo_path = logo_white if logo_white.exists() else (project_root / "assets" / "logo.png")
    if logo_path.exists():
        st.sidebar.image(str(logo_path), width=52)
    st.sidebar.markdown(
        """
        <div style="margin-top: -4px; margin-bottom: 16px; padding-bottom: 12px; border-bottom: 1px solid rgba(255, 255, 255, 0.12);">
            <div style="font-weight: 700; font-size: 1.25rem; color: #FFFFFF; letter-spacing: -0.3px;">Tonoplast</div>
            <div style="font-size: 0.74rem; color: #A3B899; margin-top: 2px;">Open-Source SCM Defense &amp; Triage</div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    telemetry = marts.get("telemetry", {})
    compute_source = marts.get("compute_source", telemetry.get("compute_source", "DUCKDB_VIEWS"))
    is_live = bool(telemetry.get("connected", client.conn is not None))
    latency_ms = marts.get("query_latency_ms", telemetry.get("latency_ms", 0.0))
    total_eval = telemetry.get("total_rows_evaluated", len(marts.get("asn_lineage_mart", [])))

    status_dot = "🟢" if is_live else "🟠"
    status_label = "DuckDB Columnar (Active)" if is_live else "Offline"
    status_color = "#6F9F78" if is_live else "#F3B05C"
    schema_label = f"{client.schema} ({client.db_path})"

    st.sidebar.markdown(
        f"""
        <div style="font-size: 0.68rem; font-weight: 700; color: #A3B899; letter-spacing: 0.8px; text-transform: uppercase; margin-bottom: 10px;">
            PLATFORM TELEMETRY
        </div>
        <div style="background-color: #1F4D3F; border: 1px solid #2B5E4E; border-radius: 8px; padding: 12px 14px; margin-bottom: 18px; box-shadow: 0 2px 6px rgba(0, 0, 0, 0.15);">
            <div style="display: flex; align-items: center; justify-content: space-between; margin-bottom: 9px; padding-bottom: 7px; border-bottom: 1px solid rgba(255, 255, 255, 0.1);">
                <span style="font-size: 0.74rem; color: #D1E0D7; font-weight: 600;">Engine:</span>
                <span style="font-size: 0.76rem; font-weight: 700; color: {status_color};">{status_dot} {status_label}</span>
            </div>
            <div style="display: flex; align-items: center; justify-content: space-between; margin-bottom: 7px;">
                <span style="font-size: 0.74rem; color: #A3B899;">Source:</span>
                <code style="font-size: 0.70rem; color: #FFFFFF; background: rgba(0, 0, 0, 0.25); padding: 2px 6px; border-radius: 4px;">{compute_source}</code>
            </div>
            <div style="display: flex; align-items: center; justify-content: space-between; margin-bottom: 7px;">
                <span style="font-size: 0.74rem; color: #A3B899;">Latency:</span>
                <span style="font-size: 0.76rem; font-weight: 600; color: #E8F2E5;">{latency_ms:.1f} ms</span>
            </div>
            <div style="display: flex; align-items: center; justify-content: space-between; margin-bottom: 7px;">
                <span style="font-size: 0.74rem; color: #A3B899;">Evaluated:</span>
                <span style="font-size: 0.76rem; font-weight: 600; color: #FFFFFF;">{total_eval:,} rows</span>
            </div>
            <div style="display: flex; align-items: center; justify-content: space-between;">
                <span style="font-size: 0.74rem; color: #A3B899;">Schema:</span>
                <span style="font-size: 0.72rem; color: #D1E0D7; font-family: monospace;">{schema_label}</span>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    st.sidebar.markdown(
        """
        <div style="font-size: 0.68rem; font-weight: 700; color: #A3B899; letter-spacing: 0.8px; text-transform: uppercase; margin-bottom: 10px;">
            SAMPLE DATASET &amp; ACTIONS
        </div>
        """,
        unsafe_allow_html=True,
    )

    if st.sidebar.button("⚡ Load Demo Batch (500 Rows)", use_container_width=True):
        client.load_demo_dataset(extra_asns=480)
        st.rerun()

    if st.sidebar.button("🚀 Stress Test Batch (5,000 Rows)", use_container_width=True):
        client.load_demo_dataset(extra_asns=4982)
        st.rerun()

    if st.sidebar.button("🧹 Clear Workspace (Empty Plant)", use_container_width=True):
        client.clear_workspace(delete_csvs=True)
        st.rerun()

    if st.sidebar.button("↩️ Reset All Overrides", use_container_width=True):
        client.reset_planner_overrides()
        st.rerun()

    st.sidebar.markdown(
        """
        <div style="font-size: 0.68rem; font-weight: 700; color: #A3B899; letter-spacing: 0.8px; text-transform: uppercase; margin-top: 18px; margin-bottom: 8px;">
            ARCHITECTURE SUMMARY
        </div>
        """,
        unsafe_allow_html=True,
    )
    with st.sidebar.expander("ℹ️ How Tonoplast Works", expanded=False):
        st.markdown(
            """
            <div style="font-size: 0.75rem; color: #E8F2E5; line-height: 1.5;">
                <b>Sub-tier suppliers</b> often send dispatches with conflicting UOMs (<code>BAG_250</code>, <code>CRATE_50</code>, <code>MT</code>), SKU aliases (<code>6204ZZ</code>), and mixed date formats.<br><br>
                Instead of dropping malformed rows into quarantine sinks, <b>Tonoplast</b> normalizes them inside DuckDB columnar views and ranks every anomaly by production revenue at risk.
            </div>
            """,
            unsafe_allow_html=True,
        )
