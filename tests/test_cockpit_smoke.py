"""End-to-End Application Smoke & UI Integration Test Suite."""

from __future__ import annotations

from pathlib import Path
import pytest
from streamlit.testing.v1 import AppTest

from tonoplast.app.theme import (
    COLOR_BRAND_PRIMARY,
    COLOR_DANGER,
    COLOR_TEXT_PRIMARY,
    format_inr_crore_lakh,
    safe_float,
)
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


def test_theme_tokens_and_formatting_utilities() -> None:
    """Verifies color tokens and financial formatting helpers."""
    assert COLOR_BRAND_PRIMARY == "#2F6B4F"
    assert COLOR_DANGER == "#B54747"
    assert COLOR_TEXT_PRIMARY == "#26332C"

    # Numeric coercion & formatting
    assert safe_float("123.45") == 123.45
    assert safe_float(None) == 0.0
    assert safe_float("invalid") == 0.0

    assert format_inr_crore_lakh(378_800_000) == "Rs 37.88 Cr"
    assert format_inr_crore_lakh(52_900_000) == "Rs 5.29 Cr"
    assert format_inr_crore_lakh(135_000) == "Rs 1.35 L"
    assert format_inr_crore_lakh(45_000) == "Rs 45,000"


def test_component_exports_and_callables() -> None:
    """Ensures all reusable UI components export valid render callables."""
    components = [
        render_header,
        render_perspective_switcher,
        render_kpi_header,
        render_sidebar,
    ]
    for comp_fn in components:
        assert callable(comp_fn), f"{comp_fn.__name__} must be a callable function"


def test_tab_module_exports_and_callables() -> None:
    """Ensures all 6 domain tab modules export valid render callables."""
    tab_callables = [
        render_triage_tab,
        render_bom_horizon_tab,
        render_scenario_simulator_tab,
        render_scale_benchmark_tab,
        render_financial_roi_tab,
        render_engine_and_import_tab,
    ]
    for tab_fn in tab_callables:
        assert callable(tab_fn), f"{tab_fn.__name__} must be a callable function"


def test_streamlit_cockpit_headless_execution() -> None:
    """E2E Smoke Test: Executes the complete Streamlit Cockpit app entrypoint.
    
    Verifies that all components, KPI headers, tabs, charts, and data tables
    render in headless mode with zero unhandled exceptions.
    """
    app_path = Path(__file__).resolve().parents[1] / "src" / "tonoplast" / "app" / "app.py"
    assert app_path.exists(), f"App entrypoint not found at {app_path}"

    from tonoplast.app.app import get_client, main

    # 1. Verify client singleton initializes and analytical marts are populated
    client = get_client()
    assert client is not None
    marts = client.compute_analytical_marts()
    required_marts = [
        "inventory_mart",
        "asn_lineage_mart",
        "bom_risk_mart",
        "financial_roi_mart",
        "triage_queue",
    ]
    for m in required_marts:
        assert m in marts, f"Required mart '{m}' missing from engine output"

    # 2. Execute main() lifecycle end-to-end (all 8 tabs and components)
    try:
        main()
    except Exception as exc:
        pytest.fail(f"Cockpit main() headless execution raised unhandled exception: {exc}")


def test_perspective_switcher_toggle_lifecycle() -> None:
    """Verifies that selecting perspective options toggles perspective mode cleanly
    without unhandled exceptions.
    """
    from unittest.mock import patch
    import streamlit as st
    from tonoplast.app.components.perspective_switcher import (
        MODE_LEGACY,
        MODE_TONOPLAST,
        activate_legacy_mode,
        activate_tonoplast_mode,
        render_perspective_switcher,
    )

    state_mock = {}
    with patch.object(st, "session_state", state_mock):
        # 1. Test state callback lifecycle
        activate_legacy_mode()
        assert state_mock.get("engine_perspective_mode") == MODE_LEGACY

        activate_tonoplast_mode()
        assert state_mock.get("engine_perspective_mode") == MODE_TONOPLAST

    # 2. Test switcher render callable in both states
    try:
        with patch.object(st, "radio", return_value=MODE_LEGACY):
            res_legacy = render_perspective_switcher()
            assert res_legacy == "TRADITIONAL_ERP"

        with patch.object(st, "radio", return_value=MODE_TONOPLAST):
            res_tonoplast = render_perspective_switcher()
            assert res_tonoplast == "TONOPLAST_ACTIVE"
    except Exception as exc:
        pytest.fail(f"Perspective switcher lifecycle raised an unhandled exception: {exc}")


def test_chaos_simulation_preset_callbacks() -> None:
    """Verifies that 1-click crisis presets update session state keys for the sliders
    properly before the What-If simulation executes.
    """
    from unittest.mock import patch
    import streamlit as st
    from tonoplast.app.tabs.tab_simulator import apply_chaos_preset

    state_mock = {}
    with patch.object(st, "session_state", state_mock):
        # 1. Test Western Ghats Monsoon preset
        apply_chaos_preset(3, 5, 1.00)
        assert state_mock["sim_version"] == 1
        assert state_mock["sim_transit_delay"] == 3
        assert state_mock["sim_quarantine_rate"] == 5
        assert state_mock["sim_demand_surge"] == 1.00

        # 2. Test Foundry Porosity Crisis preset
        apply_chaos_preset(1, 35, 1.00)
        assert state_mock["sim_version"] == 2
        assert state_mock["sim_transit_delay"] == 1
        assert state_mock["sim_quarantine_rate"] == 35
        assert state_mock["sim_demand_surge"] == 1.00

        # 3. Test Festive OEM Demand Surge preset
        apply_chaos_preset(2, 15, 1.35)
        assert state_mock["sim_version"] == 3
        assert state_mock["sim_transit_delay"] == 2
        assert state_mock["sim_quarantine_rate"] == 15
        assert state_mock["sim_demand_surge"] == 1.35

        # 4. Test Baseline Operations reset
        apply_chaos_preset(0, 0, 1.00)
        assert state_mock["sim_version"] == 4
        assert state_mock["sim_transit_delay"] == 0
        assert state_mock["sim_quarantine_rate"] == 0
        assert state_mock["sim_demand_surge"] == 1.00


def test_streamlit_cockpit_empty_workspace(tmp_path, monkeypatch) -> None:
    """Executes main() end-to-end on a clean empty workspace (TONOPLAST_DEMO_MODE=false)."""
    from tonoplast.app.app import get_client, main
    from tonoplast.engine import reset_shared_clients

    monkeypatch.setenv("DATA_OUTPUT_DIR", str(tmp_path))
    monkeypatch.setenv("TONOPLAST_DB_PATH", ":memory:")
    monkeypatch.setenv("TONOPLAST_DEMO_MODE", "false")
    reset_shared_clients()
    try:
        client = get_client()
        assert client.demo_mode is False
        marts = client.compute_analytical_marts()
        assert len(marts["triage_queue"]) == 0
        assert len(marts["bom_risk_mart"]) == 0
        assert len(marts["inventory_mart"]) == 0
        assert marts["financial_roi_mart"]["headline_roi_x"] == 0.0
        assert marts["financial_roi_mart"]["avoided_panic_freight_inr"] == 0.0
        main()
    finally:
        reset_shared_clients()


def test_currency_formatting_and_usd_cockpit_execution(tmp_path, monkeypatch) -> None:
    """Verifies multi-currency/locale formatting and non-INR cockpit headless execution."""
    from tonoplast.app.app import get_client, main
    from tonoplast.app.theme import currency_scale_unit, format_currency, summarize_workspace_metrics
    from tonoplast.engine import reset_shared_clients
    from tonoplast.engine.domain_config import WorkspaceConfig

    usd_ws = WorkspaceConfig(
        facility_name="US Plant-1",
        planner_role="Materials Lead",
        currency_code="USD",
        currency_symbol="$",
        timezone="America/Chicago",
        number_format="auto",
    )
    assert format_currency(52_900_000, workspace=usd_ws) == "$52.90 M"
    assert format_currency(-1_250_000, workspace=usd_ws) == "-$1.25 M"
    assert format_currency(45_000, workspace=usd_ws) == "$45,000"
    assert currency_scale_unit(workspace=usd_ws) == ("M", 1_000_000.0, "$")

    inr_ws = WorkspaceConfig(currency_code="INR", currency_symbol="Rs", number_format="auto")
    assert format_currency(52_900_000, workspace=inr_ws) == "Rs 5.29 Cr"
    assert format_currency(135_000, workspace=inr_ws) == "Rs 1.35 L"
    assert currency_scale_unit(workspace=inr_ws) == ("Cr", 10_000_000.0, "Rs")

    monkeypatch.setenv("DATA_OUTPUT_DIR", str(tmp_path))
    monkeypatch.setenv("TONOPLAST_DB_PATH", ":memory:")
    monkeypatch.setenv("TONOPLAST_DEMO_MODE", "true")
    monkeypatch.setenv("TONOPLAST_CURRENCY_CODE", "USD")
    monkeypatch.delenv("TONOPLAST_CURRENCY_SYMBOL", raising=False)
    monkeypatch.setenv("TONOPLAST_TIMEZONE", "America/New_York")
    reset_shared_clients()
    try:
        cfg = WorkspaceConfig.from_env()
        assert cfg.currency_symbol == "$"
        assert format_currency(5_000_000) == "$5.00 M"
        client = get_client()
        marts = client.compute_analytical_marts()
        stats = summarize_workspace_metrics(marts, client)
        assert stats["quarantined_count"] == 13
        assert stats["total_lines"] == 4
        main()
    finally:
        reset_shared_clients()




