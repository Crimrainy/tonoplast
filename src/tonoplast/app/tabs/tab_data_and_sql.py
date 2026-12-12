"""Tab 6: CSV/Excel Data Import, Portable SQL Views, Live Query Profiler & Audit Ledger."""

from __future__ import annotations

from pathlib import Path
import pandas as pd
import streamlit as st

import tonoplast.engine as tonoplast_engine
from tonoplast.engine import TonoplastClient
from tonoplast.ingestion import TABLE_SCHEMAS, load_tabular_file, validate_and_prepare_table


def render_engine_and_import_tab(
    client: TonoplastClient,
    marts: dict,
    project_root: Path | None = None,
) -> None:
    """Render Tab 6: Data Ingestion Studio, SQL Schema/Views, Query Profiler & Audit Trail."""
    if project_root is None:
        project_root = Path(__file__).resolve().parents[4]

    st.subheader("Data Ingestion Studio, SQL Views & Audit Ledger")
    st.markdown(
        f"""
        Tonoplast runs natively on **DuckDB** (`{client.schema}` schema) using portable analytical views
        and registered Python harmonization functions—requiring zero proprietary database servers.
        """
    )

    sql_dir = Path(tonoplast_engine.__file__).resolve().parent
    t_import, t_ddl, t_views, t_prof = st.tabs(
        [
            "1. CSV / Excel Upload",
            "2. Portable DDL (schema.sql)",
            "3. Analytical Views (views.sql)",
            "4. Live Profiler & Audit Ledger",
        ]
    )

    with t_import:
        st.markdown("#### Upload Supplier Dispatches or Plant Master Files (`.csv`, `.xlsx`)")
        st.caption(
            "Automatically maps vendor column headers (e.g., `Vendor SKU`, `Qty`, `Unit`, `PO No`, `ETA`) "
            "to Tonoplast's canonical schema and immediately recalculates shortages."
        )
        target_table = st.selectbox(
            "Target Table",
            options=list(TABLE_SCHEMAS.keys()),
            index=0,
        )
        req_cols = ", ".join(TABLE_SCHEMAS[target_table]["required"])
        st.info(f"Required columns (auto-mapped from common aliases): `{req_cols}`")

        uploaded = st.file_uploader(
            "Choose a CSV or Excel file",
            type=["csv", "xlsx", "xlsm"],
            key=f"uploader_{target_table}",
        )
        if uploaded is not None:
            try:
                raw_df = load_tabular_file(uploaded.getvalue(), filename=uploaded.name)
                report = validate_and_prepare_table(raw_df, target_table=target_table)
                if not report.is_valid:
                    st.error(
                        f"Missing required columns: {', '.join(report.missing_required)}. "
                        f"Mapped so far: {report.mapped_columns}"
                    )
                else:
                    st.success(
                        f"Validated {report.rows_loaded:,} rows for `{report.table_name}`. "
                        f"Mapped columns: {report.mapped_columns}"
                    )
                    for w in report.warnings:
                        st.warning(w)
                    st.dataframe(report.dataframe.head(20), use_container_width=True, hide_index=True)
                    if st.button(f"Commit {report.rows_loaded:,} Rows into {report.table_name}", type="primary"):
                        count = client.ingest_table(report.table_name, report.dataframe)
                        st.success(f"Loaded {count:,} rows into `{client.schema}.{report.table_name}`.")
                        st.rerun()
            except Exception as exc:
                st.error(f"Could not parse file: {exc}")

    with t_ddl:
        st.code((sql_dir / "schema.sql").read_text(encoding="utf-8"), language="sql")

    with t_views:
        st.code((sql_dir / "views.sql").read_text(encoding="utf-8"), language="sql")

    with t_prof:
        telemetry = marts.get("telemetry", {})
        stages = telemetry.get("latency_stages_ms", {})
        s1_ms = stages.get("view_inventory_true_atp", 0.0)
        s2_ms = stages.get("view_asn_harmonized_lineage", 0.0)
        s3_ms = stages.get("view_bom_line_starvation_risk", 0.0)
        s4_ms = stages.get("triage_and_roi_rollup", 0.0)

        c1, c2, c3, c4 = st.columns(4)
        c1.metric("True ATP Mart", f"{s1_ms:.2f} ms", "vw_inventory_true_atp")
        c2.metric("ASN Harmonization", f"{s2_ms:.2f} ms", "vw_asn_harmonized_lineage")
        c3.metric("BOM Starvation Risk", f"{s3_ms:.2f} ms", "vw_bom_line_starvation_risk")
        c4.metric("Triage & ROI Rollup", f"{s4_ms:.2f} ms", "vw_triage_dispatch_queue")

        st.markdown("---")
        counts = telemetry.get("table_row_counts", {})
        if counts:
            st.markdown("**Active DuckDB Table Row Counts:**")
            prof_table = pd.DataFrame(
                [{"Table Name": k, "Engine": "DuckDB Columnar", "Rows": f"{v:,}"} for k, v in counts.items()]
            )
            st.dataframe(prof_table, use_container_width=True, hide_index=True)

        if client.conn is not None:
            with st.expander("🔍 DuckDB Catalog Schema (DESCRIBE vw_bom_line_starvation_risk)", expanded=False):
                try:
                    desc_df = client._fetch_df(f"DESCRIBE {client.sql_schema}.vw_bom_line_starvation_risk")
                    st.dataframe(desc_df, use_container_width=True, hide_index=True)
                except Exception as ex:
                    st.caption(f"Catalog query failed: {ex}")

        st.markdown("---")
        st.markdown("**Cryptographic SHA-256 Override Audit Ledger**")
        audit_df, is_valid = client.get_verified_audit_ledger()
        if len(audit_df) == 0:
            st.caption("No planner overrides recorded yet. Approve or reset an override in Tab 1 to inspect the hash chain.")
        else:
            if is_valid:
                st.success(f"SHA-256 hash chain verified across {len(audit_df)} audit record(s).")
            else:
                st.error("Audit ledger hash chain integrity mismatch detected!")
            st.dataframe(audit_df, use_container_width=True, hide_index=True)
