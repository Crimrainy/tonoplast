"""Tonoplast: Open-Source Supply Chain Reconciliation & Shortage-Risk Cockpit."""

from __future__ import annotations

from pathlib import Path
import streamlit as st
from PIL import Image

from tonoplast.app.components import (
    render_header,
    render_kpi_header,
    render_perspective_switcher,
    render_sidebar,
)
from tonoplast.app.tabs import (
    render_bom_horizon_tab,
    render_engine_and_import_tab,
    render_financial_roi_tab,
    render_scale_benchmark_tab,
    render_scenario_simulator_tab,
    render_triage_tab,
)
from tonoplast.app.theme import (
    format_currency,
    format_inr_crore_lakh,
    inject_minimalist_theme,
    safe_float,
)
from tonoplast.engine import TonoplastClient, get_shared_client

PROJECT_ROOT = Path(__file__).resolve().parents[3]

__all__ = [
    "PROJECT_ROOT",
    "get_client",
    "main",
    "inject_minimalist_theme",
    "format_currency",
    "format_inr_crore_lakh",
    "safe_float",
]


def get_client() -> TonoplastClient:
    """Return the process-wide shared TonoplastClient synchronized with the REST API."""
    client = get_shared_client()
    st.session_state["_tonoplast_client"] = client
    return client


def main() -> None:
    """Main application lifecycle orchestrating layout, components, and tabs."""
    logo_path = PROJECT_ROOT / "assets" / "logo.png"
    logo = Image.open(logo_path) if logo_path.exists() else None
    st.set_page_config(
        page_title="Tonoplast",
        page_icon=logo,
        layout="wide",
        initial_sidebar_state="expanded",
    )
    inject_minimalist_theme()

    client = get_client()
    marts = client.compute_analytical_marts()

    render_sidebar(client, marts, project_root=PROJECT_ROOT)
    render_header(project_root=PROJECT_ROOT)

    core_rows = sum(
        len(client.tables.get(tbl, ()))
        for tbl in (
            "ITEM_MASTER",
            "SUPPLIER_MASTER",
            "BILL_OF_MATERIALS",
            "WAREHOUSE_INVENTORY_LEDGER",
            "PURCHASE_ORDER_LINES",
            "PRODUCTION_SCHEDULES",
            "ASN_LINES_RAW",
        )
    )
    if core_rows == 0:
        st.info(
            "Clean empty workspace active (0 rows loaded). Download blank CSV/Excel starter templates "
            "and upload your operational sheets in Tab **6. Data Import & SQL**, or click "
            "**⚡ Load Demo Batch (500 Rows)** in the sidebar."
        )

    perspective_mode = render_perspective_switcher(marts=marts, client=client)
    render_kpi_header(marts, client, perspective_mode=perspective_mode)

    tab1, tab2, tab3, tab4, tab5, tab6 = st.tabs(
        [
            "1. Inbound Triage",
            "2. Inventory & Starvation",
            "3. What-If Simulator",
            "4. 10k Scale Benchmark",
            "5. Financial ROI Defense",
            "6. Data Import & SQL",
        ]
    )

    with tab1:
        render_triage_tab(client, marts, perspective_mode=perspective_mode)
    with tab2:
        render_bom_horizon_tab(marts, perspective_mode=perspective_mode)
    with tab3:
        render_scenario_simulator_tab(client, marts, perspective_mode=perspective_mode)
    with tab4:
        render_scale_benchmark_tab(client, marts)
    with tab5:
        render_financial_roi_tab(client, marts, perspective_mode=perspective_mode)
    with tab6:
        render_engine_and_import_tab(client, marts, project_root=PROJECT_ROOT)


if __name__ == "__main__":
    main()
