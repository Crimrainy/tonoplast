"""Tab 1: Reconciliation Queue & Manual Dispatch Approval Workbench."""

from __future__ import annotations

from datetime import date
import pandas as pd
import streamlit as st

from tonoplast.app.theme import (
    COLOR_BRAND_PRIMARY,
    COLOR_DANGER,
    COLOR_TEXT_SECONDARY,
    format_currency,
    safe_float,
    summarize_workspace_metrics,
)
from tonoplast.engine import TonoplastClient

EXCEPTION_LABELS = {
    "SKU_DRIFT_AND_UOM_BOX": "SKU Alias + Box UOM",
    "SKU_DRIFT_AND_UOM_BAG": "SKU Alias + Bag UOM",
    "EPOCH_DATE_AND_UOM_BOX": "Unix Epoch + Box UOM",
    "SKU_HYPHEN_STRIPPED": "Hyphen Stripped SKU",
    "OCR_SKU_ALIAS_AND_BOX": "Catalog Alias + Box UOM",
    "UOM_MT_VS_KG_CLEAN_QTY": "Weight MT -> KG",
    "SPLIT_PO_AND_UOM_CRATE": "Crate UOM + Split PO",
    "SPLIT_PO_SHORT_SHIPMENT": "Split PO Short-Shipment",
    "UOM_MT_VS_KG_SHORTAGE": "MT -> KG + Short Qty",
    "SKU_ALIAS_AND_SHORT_QTY": "Catalog Alias + Short Qty",
    "DUPLICATE_ASN_RETRANSMIT": "Duplicate Retransmit",
    "WEIGHT_MT_TO_EA_INVERSION": "Weight MT -> EA",
    "SUPPLIER_DISPATCH_UPLOAD": "CSV / Excel Upload",
}

ACTION_VERDICTS = {
    "UNMATCHED_PO",
    "SKU_REVIEW_REQUIRED",
    "INVALID_OR_MISSING_ETA",
    "CRITICAL_SHORT_SHIPMENT_EXPOSED",
    "SHORT_AGAINST_PO",
}

RESOLVED_VERDICTS = {
    "FALSE_STARVATION_CLEARED_BY_UDF",
    "HARMONIZED_BUFFER_RESTORED",
    "CLEAN_MATCH",
    "DUPLICATE_PAYLOAD_SUPPRESSED",
}


def render_triage_tab(
    client: TonoplastClient,
    marts: dict,
    perspective_mode: str | None = None,
) -> None:
    """Renders Tab 1: Operational Exception Queue, Filtering, Export & Manual Overrides."""
    del perspective_mode  # Retained only if external callers pass legacy keyword arg
    triage_df: pd.DataFrame = marts["triage_queue"].copy()

    for col_name in (
        "downtime_burn_rate_hr",
        "expedited_freight_cost",
        "revenue_at_risk_net",
        "revenue_at_risk_legacy",
        "true_net_deficit_qty",
        "harmonized_shipped_qty",
        "po_ordered_qty",
        "raw_shipped_qty",
        "min_hours_to_stop_harmonized",
        "total_stoppage_exposure",
        "sku_confidence",
    ):
        if col_name in triage_df.columns:
            triage_df[col_name] = pd.to_numeric(triage_df[col_name], errors="coerce").fillna(0.0)

    if len(triage_df) == 0:
        st.subheader("Reconciliation Exception Queue")
        has_pos = len(client.tables.get("PURCHASE_ORDER_LINES", ())) > 0
        has_asns = len(client.tables.get("ASN_LINES_RAW", ())) > 0

        if not has_pos and not has_asns:
            st.markdown(
                """
                <div style="background-color: #FFFFFF; border: 1px solid #DDE5DC; border-radius: 10px; padding: 20px 22px; margin-top: 6px;">
                    <div style="font-size: 1.02rem; font-weight: 700; color: #26332C; margin-bottom: 6px;">
                        Workspace Ready — No Dispatch Data Loaded
                    </div>
                    <div style="font-size: 0.86rem; color: #526158; line-height: 1.55;">
                        Start by uploading your Purchase Orders, Inventory Counts, and Supplier Dispatches in
                        <b>Tab 3 (Import &amp; Templates)</b>, or load the sample manufacturing dataset below to inspect
                        UOM normalization, unmatched PO detection, True ATP, and BOM shortage calculations.
                    </div>
                </div>
                """,
                unsafe_allow_html=True,
            )
            st.markdown("<div style='margin-top: 12px;'></div>", unsafe_allow_html=True)
            if st.button("Load Sample Manufacturing Dataset (500 Rows)", type="primary"):
                client.load_demo_dataset(extra_asns=480)
                st.rerun()
        else:
            st.success("All evaluated supplier dispatches match purchase orders cleanly with zero queued exceptions.")
        return

    triage_df = triage_df.sort_values(
        by=["revenue_at_risk_net", "po_matched", "min_hours_to_stop_harmonized"],
        ascending=[False, True, True],
    )

    stats = summarize_workspace_metrics(marts, client)
    total_cnt = stats["flagged_count"]
    action_cnt = stats["action_required_count"]
    resolved_cnt = stats["auto_resolved_count"]

    col_title, col_filter, col_export = st.columns([1.25, 1.15, 0.55], vertical_alignment="center")
    with col_title:
        st.markdown(
            """
            <div style="margin-bottom: 4px;">
                <div style="font-size: 1.12rem; font-weight: 700; color: #26332C; letter-spacing: -0.2px;">
                    Reconciliation Exception Queue
                </div>
                <div style="font-size: 0.79rem; color: #68756B; margin-top: 2px;">
                    Surfaces unmatched POs, SKU/UOM conversions, short shipments, and duplicate notices.
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    with col_filter:
        opt_all = f"All Flagged ({total_cnt})"
        opt_action = f"Action Required ({action_cnt})"
        opt_resolved = f"Auto-Resolved ({resolved_cnt})"
        selected_filter = st.radio(
            "Filter Queue",
            [opt_all, opt_action, opt_resolved],
            horizontal=True,
            label_visibility="collapsed",
        )
        if selected_filter == opt_action:
            filtered_df = triage_df[triage_df["operational_verdict"].isin(ACTION_VERDICTS)]
        elif selected_filter == opt_resolved:
            filtered_df = triage_df[triage_df["operational_verdict"].isin(RESOLVED_VERDICTS)]
        else:
            filtered_df = triage_df

    with col_export:
        st.download_button(
            "Export (.xlsx)",
            data=client.export_reconciliation_workbook(),
            file_name="tonoplast_reconciliation_pack.xlsx",
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            use_container_width=True,
            key="export_reconciliation_triage",
        )

    if len(filtered_df) == 0:
        st.info("No rows match the selected queue filter.")
        return

    def _fmt_status(row: pd.Series) -> str:
        verdict = str(row["operational_verdict"])
        net_risk = safe_float(row["revenue_at_risk_net"])
        if verdict == "DUPLICATE_PAYLOAD_SUPPRESSED":
            return "Duplicate Ignored"
        if verdict == "UNMATCHED_PO":
            return "Unmatched PO"
        if verdict == "SKU_REVIEW_REQUIRED":
            return "SKU Review"
        if verdict == "INVALID_OR_MISSING_ETA":
            return "Missing ETA"
        if verdict == "CRITICAL_SHORT_SHIPMENT_EXPOSED" or net_risk > 0:
            return "Line Shortage"
        if verdict == "SHORT_AGAINST_PO":
            return "Short vs PO"
        if verdict == "CLEAN_MATCH":
            return "Clean Match"
        return "UOM/SKU Resolved"

    def _fmt_submitted(row: pd.Series) -> str:
        uom = str(row["raw_shipped_uom"])
        qty = safe_float(row["raw_shipped_qty"])
        qty_str = f"{qty:.3f}" if uom == "MT" else f"{qty:,.0f}"
        return f"{row['raw_supplier_sku']} ({qty_str} {uom})"

    def _fmt_normalized(row: pd.Series) -> str:
        qty = safe_float(row["harmonized_shipped_qty"])
        po_q = safe_float(row.get("po_ordered_qty", 0.0))
        uom = str(row["canonical_uom"])
        if po_q > 0:
            return f"{qty:,.0f} / {po_q:,.0f} {uom}"
        return f"{qty:,.0f} {uom}"

    def _fmt_match_note(row: pd.Series) -> str:
        raw_anom = str(row.get("anomaly_type", ""))
        label = EXCEPTION_LABELS.get(raw_anom, raw_anom)
        method = str(row.get("sku_match_method", ""))
        return f"{row['resolved_part_num']} ({method})" if row["operational_verdict"] == "UNMATCHED_PO" else label

    def _fmt_exposure(row: pd.Series) -> str:
        if str(row["operational_verdict"]) == "DUPLICATE_PAYLOAD_SUPPRESSED":
            return "Suppressed"
        return format_currency(row["revenue_at_risk_net"])

    display_df = pd.DataFrame(
        {
            "Status": filtered_df.apply(_fmt_status, axis=1),
            "Dispatch": filtered_df["asn_line_id"],
            "PO": filtered_df["po_number_ref"],
            "Supplier": filtered_df["supplier_name"],
            "Submitted": filtered_df.apply(_fmt_submitted, axis=1),
            "Conversion": filtered_df.apply(_fmt_match_note, axis=1),
            "Norm / PO Qty": filtered_df.apply(_fmt_normalized, axis=1),
            "Exposure": filtered_df.apply(_fmt_exposure, axis=1),
        }
    )
    st.dataframe(
        display_df,
        use_container_width=True,
        hide_index=True,
        height=345,
        column_config={
            "Status": st.column_config.TextColumn(width="small"),
            "Dispatch": st.column_config.TextColumn(width="small"),
            "PO": st.column_config.TextColumn(width="small"),
            "Supplier": st.column_config.TextColumn(width="medium"),
            "Submitted": st.column_config.TextColumn(width="medium"),
            "Conversion": st.column_config.TextColumn(width="medium"),
            "Norm / PO Qty": st.column_config.TextColumn(width="small"),
            "Exposure": st.column_config.TextColumn(width="small"),
        },
    )

    st.markdown(
        f"""
        <div style="font-size: 0.72rem; font-weight: 700; color: {COLOR_TEXT_SECONDARY}; letter-spacing: 0.7px; text-transform: uppercase; margin-top: 18px; margin-bottom: 8px;">
            Manual Review &amp; Approval
        </div>
        """,
        unsafe_allow_html=True,
    )

    priority_ids = [
        x
        for x in filtered_df["asn_line_id"].tolist()
        if str(filtered_df.loc[filtered_df["asn_line_id"] == x, "operational_verdict"].values[0]) in ACTION_VERDICTS
        or safe_float(filtered_df.loc[filtered_df["asn_line_id"] == x, "revenue_at_risk_net"].values[0]) > 0
    ]
    options = priority_ids if priority_ids else filtered_df["asn_line_id"].tolist()

    selected_id = st.selectbox(
        "Select Dispatch Line:",
        options=options,
        format_func=lambda x: (
            f"{x} | PO: {filtered_df.loc[filtered_df['asn_line_id'] == x, 'po_number_ref'].values[0]} | "
            f"{filtered_df.loc[filtered_df['asn_line_id'] == x, 'supplier_name'].values[0]} | "
            f"Exposure: {format_currency(filtered_df.loc[filtered_df['asn_line_id'] == x, 'revenue_at_risk_net'].values[0])}"
        ),
        label_visibility="collapsed",
    )

    sel_row = filtered_df[filtered_df["asn_line_id"] == selected_id].iloc[0]
    col_a, col_b, col_c = st.columns(3)

    with col_a:
        st.markdown(
            f"""
            <div class="tonoplast-tile">
                <div class="tonoplast-tile-title">1. Submitted Dispatch</div>
                <div class="tonoplast-tile-row"><span class="tonoplast-tile-label">Supplier:</span><span class="tonoplast-tile-val">{sel_row['supplier_name']}</span></div>
                <div class="tonoplast-tile-row"><span class="tonoplast-tile-label">Source:</span><span class="tonoplast-tile-val">{sel_row['source_format']}</span></div>
                <div class="tonoplast-tile-row"><span class="tonoplast-tile-label">Submitted SKU:</span><span class="tonoplast-tile-val" style="font-weight: 700;">{sel_row['raw_supplier_sku']}</span></div>
                <div class="tonoplast-tile-row"><span class="tonoplast-tile-label">Submitted Qty:</span><span class="tonoplast-tile-val">{sel_row['raw_shipped_qty']} {sel_row['raw_shipped_uom']}</span></div>
                <div class="tonoplast-tile-row"><span class="tonoplast-tile-label">Reported ETA:</span><span class="tonoplast-tile-val">{sel_row['raw_eta_date'] or 'Missing'}</span></div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    parsed_eta_raw = sel_row.get("harmonized_eta_date")
    parsed_eta_str = str(parsed_eta_raw)[:10] if pd.notna(parsed_eta_raw) and str(parsed_eta_raw) not in ("None", "NaT", "") else str(date.today())

    with col_b:
        st.markdown(
            f"""
            <div class="tonoplast-tile-highlight">
                <div class="tonoplast-tile-title-green">2. Normalized Result</div>
                <div class="tonoplast-tile-row"><span class="tonoplast-tile-label">Resolved Part:</span><span class="tonoplast-tile-val" style="color: {COLOR_BRAND_PRIMARY}; font-weight: 700;">{sel_row['resolved_part_num']}</span></div>
                <div class="tonoplast-tile-row"><span class="tonoplast-tile-label">Match Method:</span><span class="tonoplast-tile-val">{sel_row['sku_match_method']} ({sel_row['sku_confidence']:.2f})</span></div>
                <div class="tonoplast-tile-row"><span class="tonoplast-tile-label">Normalized Qty:</span><span class="tonoplast-tile-val" style="color: {COLOR_BRAND_PRIMARY}; font-weight: 700;">{sel_row['harmonized_shipped_qty']:,.1f} {sel_row['canonical_uom']}</span></div>
                <div class="tonoplast-tile-row"><span class="tonoplast-tile-label">PO Ordered Qty:</span><span class="tonoplast-tile-val">{sel_row['po_ordered_qty']:,.0f} {sel_row['canonical_uom']}</span></div>
                <div class="tonoplast-tile-row"><span class="tonoplast-tile-label">Normalized ETA:</span><span class="tonoplast-tile-val">{parsed_eta_str if pd.notna(parsed_eta_raw) and str(parsed_eta_raw) not in ('None', 'NaT', '') else 'Missing / Invalid'}</span></div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    with col_c:
        hrs_stop = safe_float(sel_row["min_hours_to_stop_harmonized"])
        net_exp = safe_float(sel_row["revenue_at_risk_net"])
        po_matched = bool(sel_row.get("po_matched", True))
        qty_var = max(0.0, safe_float(sel_row["po_ordered_qty"]) - safe_float(sel_row["harmonized_shipped_qty"]))
        exp_color = COLOR_DANGER if (net_exp > 0 or not po_matched) else COLOR_BRAND_PRIMARY
        st.markdown(
            f"""
            <div class="tonoplast-tile">
                <div class="tonoplast-tile-title">3. Order &amp; Production Impact</div>
                <div class="tonoplast-tile-row"><span class="tonoplast-tile-label">PO Status:</span><span class="tonoplast-tile-val" style="color: {exp_color};">{'Matched Open PO' if po_matched else 'Unmatched PO'}</span></div>
                <div class="tonoplast-tile-row"><span class="tonoplast-tile-label">Affected Lines:</span><span class="tonoplast-tile-val">{sel_row['affected_lines']}</span></div>
                <div class="tonoplast-tile-row"><span class="tonoplast-tile-label">Coverage Window:</span><span class="tonoplast-tile-val">{hrs_stop:.1f} hrs</span></div>
                <div class="tonoplast-tile-row"><span class="tonoplast-tile-label">Qty Shortfall vs PO:</span><span class="tonoplast-tile-val">{qty_var:,.1f} {sel_row['canonical_uom']}</span></div>
                <div class="tonoplast-tile-row"><span class="tonoplast-tile-label">Confirmed Exposure:</span><span class="tonoplast-tile-val" style="color: {exp_color}; font-weight: 700;">{format_currency(net_exp)}</span></div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    st.markdown("<div style='margin-top: 10px;'></div>", unsafe_allow_html=True)
    ov_df = client.tables.get("ASN_PLANNER_OVERRIDES", pd.DataFrame())
    already_overridden = len(ov_df) > 0 and str(selected_id) in set(ov_df["asn_line_id"].astype(str))

    b1, b2, b3 = st.columns([1.2, 1.2, 0.8])
    with b1:
        if st.button(
            f"Approve Normalized Qty ({sel_row['harmonized_shipped_qty']:,.0f} {sel_row['canonical_uom']})",
            use_container_width=True,
        ):
            write_ms = client.approve_harmonization_override(
                asn_line_id=str(sel_row["asn_line_id"]),
                resolved_part_num=str(sel_row["resolved_part_num"]),
                normalized_qty=float(sel_row["harmonized_shipped_qty"]),
                normalized_uom=str(sel_row["canonical_uom"]),
                normalized_eta_date=parsed_eta_str,
                action="PLANNER_APPROVED_NORMALIZATION",
            )
            st.success(f"Approved override for {sel_row['asn_line_id']} ({write_ms:.1f} ms).")
            st.rerun()

    with b2:
        target_po_qty = float(sel_row["po_ordered_qty"]) if float(sel_row["po_ordered_qty"]) > 0 else float(sel_row["harmonized_shipped_qty"])
        if st.button(
            f"Approve Full PO Coverage ({target_po_qty:,.0f} {sel_row['canonical_uom']})",
            type="primary",
            use_container_width=True,
        ):
            write_ms = client.approve_harmonization_override(
                asn_line_id=str(sel_row["asn_line_id"]),
                resolved_part_num=str(sel_row["resolved_part_num"]),
                normalized_qty=target_po_qty,
                normalized_uom=str(sel_row["canonical_uom"]),
                normalized_eta_date=parsed_eta_str,
                action="EXPEDITED_SHORTFALL_COVERED",
            )
            st.success(f"Updated planned receipt quantity to {target_po_qty:,.0f} {sel_row['canonical_uom']} ({write_ms:.1f} ms).")
            st.rerun()

    with b3:
        if already_overridden:
            if st.button("Revert Override", use_container_width=True):
                client.revert_planner_override(str(sel_row["asn_line_id"]))
                st.success(f"Reverted manual override for {sel_row['asn_line_id']}.")
                st.rerun()
        else:
            st.button("Revert Override", disabled=True, use_container_width=True)
