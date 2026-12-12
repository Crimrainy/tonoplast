"""Tonoplast: Open-Source Supply Chain Reconciliation & Shortage-Risk App."""

from __future__ import annotations

from pathlib import Path
import streamlit as st
from PIL import Image

from tonoplast.app.components import (
    render_header,
    render_kpi_header,
    render_sidebar,
)
from tonoplast.app.tabs import (
    render_audit_and_sql_tab,
    render_bom_horizon_tab,
    render_engine_and_import_tab,
    render_scenario_simulator_tab,
    render_triage_tab,
)
from tonoplast.app.theme import (
    format_currency,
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
    "safe_float",
]


def get_client() -> TonoplastClient:
    """Return the process-wide shared TonoplastClient synchronized with the REST API."""
    client = get_shared_client()
    st.session_state["_tonoplast_client"] = client
    return client


def main() -> None:
    """Main application lifecycle orchestrating workspace layout and operational tabs."""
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
    render_kpi_header(marts, client)

    tab1, tab2, tab3, tab4, tab5 = st.tabs(
        [
            "1. Reconciliation Queue",
            "2. Inventory & BOM",
            "3. Import & Templates",
            "4. What-If Planner",
            "5. Audit & SQL",
        ]
    )

    with tab1:
        render_triage_tab(client, marts)
    with tab2:
        render_bom_horizon_tab(marts)
    with tab3:
        render_engine_and_import_tab(client, marts, project_root=PROJECT_ROOT)
    with tab4:
        render_scenario_simulator_tab(client, marts)
    with tab5:
        render_audit_and_sql_tab(client, marts, project_root=PROJECT_ROOT)


if __name__ == "__main__":
    main()
