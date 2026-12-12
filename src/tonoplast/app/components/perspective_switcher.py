"""Executive Perspective & Engine Mode Switcher Component.

Provides an A/B inspector comparing legacy gate rejections vs Tonoplast Guard:
1. ERP Baseline (Panic State) [DEFAULT]:
   - What legacy batch validation sees without SKU/UOM harmonization.
   - Quarantines shipments due to packaging and vendor code drift.
   - Assumes zero stock in transit and naive warehouse book stock.
2. Tonoplast Guard (Columnar Active Guard):
   - Harmonizes UOMs, fuzzy SKUs, and ambiguous dates in-database.
   - Separates false alarms from genuine physical supply shortages.
   - Exposes True ATP stock after deducting quality holds and phantom variance.
"""

from __future__ import annotations

from typing import Any
import streamlit as st

from tonoplast.app.theme import (
    COLOR_BRAND_PRIMARY,
    COLOR_BRAND_SOFT,
    COLOR_DANGER,
    COLOR_TEXT_SECONDARY,
    format_currency,
    summarize_workspace_metrics,
)

MODE_LEGACY = "ERP Baseline"
MODE_TONOPLAST = "Tonoplast Guard"


def activate_tonoplast_mode() -> None:
    """Streamlit on_click callback to engage Tonoplast before script execution."""
    st.session_state["engine_perspective_mode"] = MODE_TONOPLAST


def activate_legacy_mode() -> None:
    """Streamlit on_click callback to engage Traditional ERP before script execution."""
    st.session_state["engine_perspective_mode"] = MODE_LEGACY


def render_perspective_switcher(marts: dict | None = None, client: Any = None) -> str:
    """Renders the executive perspective switcher bar matching the Tonoplast design spec.

    Defaults to ERP Baseline so viewers immediately witness the legacy crisis
    before turning ON Tonoplast Guard.
    Returns: 'TRADITIONAL_ERP' or 'TONOPLAST_ACTIVE'.
    """
    if "engine_perspective_mode" not in st.session_state:
        st.session_state["engine_perspective_mode"] = MODE_LEGACY

    current_val = st.session_state.get("engine_perspective_mode", MODE_LEGACY)
    is_tonoplast = (current_val == MODE_TONOPLAST)

    # Server-rendered CSS fallback based on current perspective mode
    css_server_fallback = """
        .st-key-engine_perspective_mode [data-testid="stRadioGroup"] > *:last-child label {
            background-color: #23533F !important;
            box-shadow: 0 2px 8px rgba(35, 83, 63, 0.28) !important;
        }
        .st-key-engine_perspective_mode [data-testid="stRadioGroup"] > *:last-child label [data-testid="stMarkdownContainer"] p {
            color: #FFFFFF !important;
            font-weight: 700 !important;
        }
        .st-key-engine_perspective_mode [data-testid="stRadioGroup"] > *:last-child label [data-testid="stMarkdownContainer"] p::before {
            background-color: #4ECA8B !important;
            box-shadow: 0 0 5px rgba(78, 202, 139, 0.65) !important;
        }
        .st-key-engine_perspective_mode [data-testid="stRadioGroup"] > *:first-child label {
            background-color: transparent !important;
            box-shadow: none !important;
        }
        .st-key-engine_perspective_mode [data-testid="stRadioGroup"] > *:first-child label [data-testid="stMarkdownContainer"] p {
            color: #4A5850 !important;
            font-weight: 500 !important;
        }
        .st-key-engine_perspective_mode [data-testid="stRadioGroup"] > *:first-child label [data-testid="stMarkdownContainer"] p::before {
            background-color: #9AA59D !important;
            box-shadow: none !important;
        }
    """ if is_tonoplast else """
        .st-key-engine_perspective_mode [data-testid="stRadioGroup"] > *:first-child label {
            background-color: #FFFFFF !important;
            box-shadow: 0 2px 6px rgba(0, 0, 0, 0.08) !important;
        }
        .st-key-engine_perspective_mode [data-testid="stRadioGroup"] > *:first-child label [data-testid="stMarkdownContainer"] p {
            color: #26332C !important;
            font-weight: 700 !important;
        }
        .st-key-engine_perspective_mode [data-testid="stRadioGroup"] > *:first-child label [data-testid="stMarkdownContainer"] p::before {
            background-color: #B54747 !important;
            box-shadow: 0 0 3px rgba(181, 71, 71, 0.45) !important;
        }
        .st-key-engine_perspective_mode [data-testid="stRadioGroup"] > *:last-child label {
            background-color: transparent !important;
            box-shadow: none !important;
        }
        .st-key-engine_perspective_mode [data-testid="stRadioGroup"] > *:last-child label [data-testid="stMarkdownContainer"] p {
            color: #4A5850 !important;
            font-weight: 500 !important;
        }
        .st-key-engine_perspective_mode [data-testid="stRadioGroup"] > *:last-child label [data-testid="stMarkdownContainer"] p::before {
            background-color: #9AA59D !important;
            box-shadow: none !important;
        }
    """

    st.markdown(
        f"""
        <style>
        /* Scoped Execution Mode Segmented Pill */
        .st-key-engine_perspective_mode {{
            margin-top: 0px !important;
            margin-bottom: 0px !important;
        }}
        .st-key-engine_perspective_mode [data-testid="stRadio"] {{
            margin-bottom: 0px !important;
            padding-bottom: 0px !important;
        }}
        .st-key-engine_perspective_mode [data-testid="stRadio"] > label {{
            display: none !important;
        }}
        /* Outer capsule track */
        .st-key-engine_perspective_mode [data-testid="stRadioGroup"] {{
            display: inline-flex !important;
            flex-direction: row !important;
            align-items: center !important;
            background-color: #E6ECE5 !important;
            border-radius: 9999px !important;
            padding: 4px !important;
            gap: 4px !important;
            border: 1px solid rgba(0, 0, 0, 0.05) !important;
            width: fit-content !important;
            box-sizing: border-box !important;
        }}
        /* Hide default Streamlit radio circles and inputs completely */
        .st-key-engine_perspective_mode [data-testid="stRadioOption"] > *:first-child,
        .st-key-engine_perspective_mode [data-testid="stRadio"] input[type="radio"],
        .st-key-engine_perspective_mode [data-testid="stRadio"] [role="radiogroup"] label > div:first-child,
        .st-key-engine_perspective_mode [data-testid="stRadio"] [role="radiogroup"] label > span:first-child {{
            display: none !important;
            visibility: hidden !important;
            width: 0 !important;
            height: 0 !important;
            margin: 0 !important;
            padding: 0 !important;
        }}
        /* Pill segments */
        .st-key-engine_perspective_mode [data-testid="stRadioGroup"] label {{
            display: inline-flex !important;
            align-items: center !important;
            justify-content: center !important;
            margin: 0 !important;
            padding: 7px 20px !important;
            border-radius: 9999px !important;
            cursor: pointer !important;
            background-color: transparent !important;
            transition: all 0.2s cubic-bezier(0.4, 0, 0.2, 1) !important;
            user-select: none !important;
            min-height: 34px !important;
        }}
        /* Text inside segment */
        .st-key-engine_perspective_mode [data-testid="stRadioGroup"] label [data-testid="stMarkdownContainer"] p {{
            font-size: 0.82rem !important;
            font-weight: 600 !important;
            margin: 0 !important;
            line-height: 1.2 !important;
            white-space: nowrap !important;
            display: inline-flex !important;
            align-items: center !important;
            letter-spacing: 0.15px !important;
            transition: color 0.18s ease !important;
        }}
        /* Dot indicator before label */
        .st-key-engine_perspective_mode [data-testid="stRadioGroup"] label [data-testid="stMarkdownContainer"] p::before {{
            content: "" !important;
            display: inline-block !important;
            width: 7px !important;
            height: 7px !important;
            border-radius: 50% !important;
            margin-right: 8px !important;
            background-color: #9AA59D !important;
            transition: all 0.18s ease !important;
        }}

        /* --- Client-side dynamic state via :has() --- */
        /* Left: ERP Baseline Active */
        .st-key-engine_perspective_mode [data-testid="stRadioGroup"] > *:first-child label:has(input:checked) {{
            background-color: #FFFFFF !important;
            box-shadow: 0 2px 6px rgba(0, 0, 0, 0.08) !important;
        }}
        .st-key-engine_perspective_mode [data-testid="stRadioGroup"] > *:first-child label:has(input:checked) [data-testid="stMarkdownContainer"] p {{
            color: #26332C !important;
            font-weight: 700 !important;
        }}
        .st-key-engine_perspective_mode [data-testid="stRadioGroup"] > *:first-child label:has(input:checked) [data-testid="stMarkdownContainer"] p::before {{
            background-color: #B54747 !important;
            box-shadow: 0 0 3px rgba(181, 71, 71, 0.45) !important;
        }}

        /* Right: Tonoplast Guard Active */
        .st-key-engine_perspective_mode [data-testid="stRadioGroup"] > *:last-child label:has(input:checked) {{
            background-color: #23533F !important;
            box-shadow: 0 2px 8px rgba(35, 83, 63, 0.28) !important;
        }}
        .st-key-engine_perspective_mode [data-testid="stRadioGroup"] > *:last-child label:has(input:checked) [data-testid="stMarkdownContainer"] p {{
            color: #FFFFFF !important;
            font-weight: 700 !important;
        }}
        .st-key-engine_perspective_mode [data-testid="stRadioGroup"] > *:last-child label:has(input:checked) [data-testid="stMarkdownContainer"] p::before {{
            background-color: #4ECA8B !important;
            box-shadow: 0 0 5px rgba(78, 202, 139, 0.65) !important;
        }}

        /* Inactive states hover */
        .st-key-engine_perspective_mode [data-testid="stRadioGroup"] label:not(:has(input:checked)) [data-testid="stMarkdownContainer"] p {{
            color: #4A5850 !important;
            font-weight: 500 !important;
        }}
        .st-key-engine_perspective_mode [data-testid="stRadioGroup"] label:not(:has(input:checked)):hover {{
            background-color: rgba(255, 255, 255, 0.5) !important;
        }}

        /* Interactive Alert Drawer (HTML details/summary) */
        details.tonoplast-alert-drawer {{
            border-radius: 8px;
            margin-top: 10px;
            margin-bottom: 14px;
            transition: all 0.2s ease;
        }}
        details.tonoplast-alert-drawer summary {{
            list-style: none !important;
            outline: none !important;
            cursor: pointer !important;
            user-select: none !important;
        }}
        details.tonoplast-alert-drawer summary::-webkit-details-marker {{
            display: none !important;
        }}
        details.tonoplast-alert-drawer summary::marker {{
            display: none !important;
        }}
        details.tonoplast-alert-drawer .label-open {{
            display: none;
        }}
        details.tonoplast-alert-drawer[open] .label-closed {{
            display: none;
        }}
        details.tonoplast-alert-drawer[open] .label-open {{
            display: inline;
        }}
        details.tonoplast-alert-drawer[open] .alert-chevron {{
            transform: rotate(180deg) !important;
        }}

        {css_server_fallback}
        </style>
        """,
        unsafe_allow_html=True,
    )

    st.markdown(
        """
        <div style="font-size: 0.70rem; font-weight: 700; letter-spacing: 0.8px; color: #68756B; text-transform: uppercase; margin-bottom: 6px;">
            EXECUTION MODE
        </div>
        """,
        unsafe_allow_html=True,
    )
    selected_mode = st.radio(
        "Execution Mode",
        [MODE_LEGACY, MODE_TONOPLAST],
        key="engine_perspective_mode",
        label_visibility="collapsed",
        horizontal=True,
    )

    is_tonoplast = (selected_mode == MODE_TONOPLAST)
    stats = summarize_workspace_metrics(marts, client)
    q_cnt = stats["quarantined_count"]
    cleared_cnt = stats["non_threat_count"]
    lines_total = stats["total_lines"]
    lines_legacy_risk = stats["lines_legacy_at_risk"]
    earliest_legacy_hrs = stats["earliest_legacy_hrs"]
    net_risk_lines = stats["net_at_risk_lines"]
    at_risk_line_label = ", ".join(net_risk_lines) if net_risk_lines else "none"
    net_risk_fmt = format_currency(stats["actual_net_risk_val"])
    cleared_val_fmt = format_currency(stats["cleared_val"])
    secured_cnt = stats["secured_lines"]

    # Informational Slim Alert Strip with Expandable Diagnostic Drawer
    if not is_tonoplast:
        if q_cnt == 0 and lines_total == 0:
            legacy_summary = "No active inbound ASNs or production schedules loaded yet."
            legacy_detail = (
                "Upload your operational CSV/Excel sheets in Tab <b>6. Data Import &amp; SQL</b> or load a demo batch "
                "from the sidebar to inspect gate quarantine rejections versus harmonized stock."
            )
        else:
            legacy_summary = (
                f"{q_cnt} supplier ASN{'s' if q_cnt != 1 else ''} quarantined at gate &bull; "
                f"{lines_legacy_risk} of {lines_total} lines at risk &bull; {earliest_legacy_hrs:.1f}h to line-stop"
            )
            legacy_detail = (
                f"Legacy batch rules rejected {q_cnt} inbound ASN dispatch{'es' if q_cnt != 1 else ''} due to SKU aliases, "
                f"packaging unit drift, or date ambiguity—assuming zero stock in transit across "
                f"{lines_legacy_risk} active production line{'s' if lines_legacy_risk != 1 else ''}. "
                "Toggle to <b>Tonoplast Guard</b> above to engage in-memory reconciliation."
            )
        st.markdown(
            f"""
            <details class="tonoplast-alert-drawer" style="background-color: #FDF5F5; border: 1px solid #F5DADA; border-left: 4px solid {COLOR_DANGER}; border-radius: 8px; padding: 10px 14px; box-shadow: 0 1px 3px rgba(181, 71, 71, 0.05);">
                <summary style="display: flex; align-items: center; justify-content: space-between; gap: 12px; cursor: pointer; width: 100%;">
                    <div style="display: flex; align-items: flex-start; gap: 10px;">
                        <svg width="20" height="20" viewBox="0 0 24 24" fill="#9A3838" style="flex-shrink: 0; margin-top: 2px;">
                            <path d="M12 2L1 21h22L12 2zm0 3.5L19.8 19H4.2L12 5.5zM11 10v4h2v-4h-2zm0 6v2h2v-2h-2z"/>
                        </svg>
                        <div>
                            <div style="display: flex; align-items: center; gap: 8px;">
                                <strong style="color: #8C2E2E; font-size: 0.88rem; font-weight: 700; letter-spacing: 0.1px;">Traditional ERP alert</strong>
                                <span style="background-color: #F8DADA; color: #8C2E2E; font-size: 0.68rem; font-weight: 700; padding: 1px 7px; border-radius: 10px;">{q_cnt} ASNs</span>
                            </div>
                            <div style="font-size: 0.77rem; color: {COLOR_TEXT_SECONDARY}; margin-top: 3px; font-weight: 400; line-height: 1.3;">
                                {legacy_summary}
                            </div>
                        </div>
                    </div>
                    <div style="font-size: 0.76rem; color: {COLOR_TEXT_SECONDARY}; font-weight: 500; display: flex; align-items: center; gap: 4px; white-space: nowrap; margin-left: auto;">
                        <span class="label-closed">View details</span>
                        <span class="label-open">Hide details</span>
                        <span class="alert-chevron" style="display: inline-block; transition: transform 0.2s ease; font-size: 0.70rem; margin-left: 3px;">&#x25BE;</span>
                    </div>
                </summary>
                <div style="border-top: 1px dashed #F0C4C4; margin-top: 10px; padding-top: 8px; font-size: 0.77rem; color: #4A5850; line-height: 1.5;">
                    {legacy_detail}
                </div>
            </details>
            """,
            unsafe_allow_html=True,
        )
    else:
        if q_cnt == 0 and lines_total == 0:
            guard_summary = "Ready for CSV/Excel ingestion &bull; 0 active shortages in workspace"
            guard_detail = (
                "DuckDB views and Python harmonization UDFs are live. Upload supplier dispatches, inventory counts, "
                "and BOM schedules in Tab <b>6. Data Import &amp; SQL</b> to evaluate shortages."
            )
        else:
            guard_summary = (
                f"{cleared_cnt} false alarm{'s' if cleared_cnt != 1 else ''} dissolved in columnar RAM &bull; "
                f"Genuine net shortage: {net_risk_fmt}"
                + (f" ({at_risk_line_label})" if net_risk_lines else " (all lines buffered)")
            )
            guard_detail = (
                f"In-database Python 3 UDFs normalized packaging multipliers and resolved SKU drift in-memory. "
                f"{cleared_val_fmt} of false starvation threats cleared. {secured_cnt} of {lines_total} active lines "
                f"remain buffered; genuine shortage isolated to {net_risk_fmt}"
                + (f" on {at_risk_line_label}." if net_risk_lines else ".")
            )
        st.markdown(
            f"""
            <details class="tonoplast-alert-drawer" style="background-color: {COLOR_BRAND_SOFT}; border: 1px solid #C6DBC3; border-left: 4px solid {COLOR_BRAND_PRIMARY}; border-radius: 8px; padding: 10px 14px; box-shadow: 0 1px 3px rgba(47, 107, 79, 0.04);">
                <summary style="display: flex; align-items: center; justify-content: space-between; gap: 12px; cursor: pointer; width: 100%;">
                    <div style="display: flex; align-items: flex-start; gap: 10px;">
                        <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="{COLOR_BRAND_PRIMARY}" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" style="flex-shrink: 0; margin-top: 2px;">
                            <path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"></path>
                            <polyline points="9 12 11 14 15 10"></polyline>
                        </svg>
                        <div>
                            <div style="display: flex; align-items: center; gap: 8px;">
                                <strong style="color: {COLOR_BRAND_PRIMARY}; font-size: 0.88rem; font-weight: 700; letter-spacing: 0.1px;">Tonoplast In-DB Active Guard</strong>
                                <span style="background-color: #DCEFE0; color: {COLOR_BRAND_PRIMARY}; font-size: 0.68rem; font-weight: 700; padding: 1px 7px; border-radius: 10px;">{cleared_cnt} Cleared</span>
                            </div>
                            <div style="font-size: 0.77rem; color: {COLOR_TEXT_SECONDARY}; margin-top: 3px; font-weight: 400; line-height: 1.3;">
                                {guard_summary}
                            </div>
                        </div>
                    </div>
                    <div style="font-size: 0.76rem; color: {COLOR_TEXT_SECONDARY}; font-weight: 500; display: flex; align-items: center; gap: 4px; white-space: nowrap; margin-left: auto;">
                        <span class="label-closed">View details</span>
                        <span class="label-open">Hide details</span>
                        <span class="alert-chevron" style="display: inline-block; transition: transform 0.2s ease; font-size: 0.70rem; margin-left: 3px;">&#x25BE;</span>
                    </div>
                </summary>
                <div style="border-top: 1px dashed #C6DBC3; margin-top: 10px; padding-top: 8px; font-size: 0.77rem; color: #2D4036; line-height: 1.5;">
                    {guard_detail}
                </div>
            </details>
            """,
            unsafe_allow_html=True,
        )

    return "TONOPLAST_ACTIVE" if is_tonoplast else "TRADITIONAL_ERP"
