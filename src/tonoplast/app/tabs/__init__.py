"""Operational Tab Modules for Tonoplast Cockpit."""

from tonoplast.app.tabs.tab_benchmark import render_scale_benchmark_tab
from tonoplast.app.tabs.tab_data_and_sql import render_engine_and_import_tab
from tonoplast.app.tabs.tab_financial_roi import render_financial_roi_tab
from tonoplast.app.tabs.tab_simulator import apply_chaos_preset, render_scenario_simulator_tab
from tonoplast.app.tabs.tab_starvation import render_bom_horizon_tab
from tonoplast.app.tabs.tab_triage import render_triage_tab

__all__ = [
    "apply_chaos_preset",
    "render_triage_tab",
    "render_bom_horizon_tab",
    "render_scenario_simulator_tab",
    "render_scale_benchmark_tab",
    "render_financial_roi_tab",
    "render_engine_and_import_tab",
]
