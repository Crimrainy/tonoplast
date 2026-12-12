"""Tab 6: CSV/Excel Data Import, Portable SQL Views, Live Query Profiler & Audit Ledger."""

from __future__ import annotations

from pathlib import Path
import pandas as pd
import streamlit as st

import tonoplast.engine as tonoplast_engine
from tonoplast.engine import TonoplastClient
from tonoplast.ingestion import (
    TABLE_DESCRIPTIONS,
    TABLE_SCHEMAS,
    TEMPLATE_TABLE_ORDER,
    export_all_templates_xlsx,
    export_table_template,
    load_tabular_file,
    validate_and_prepare_table,
)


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
        st.markdown("#### Guided Workspace Templates & Onboarding")
        c_act1, c_act2, c_act3, c_act4 = st.columns([1.4, 1.2, 1.0, 1.0])
        with c_act1:
            include_examples = st.checkbox(
                "Include 1 sample example row in downloaded templates",
                value=True,
                key="template_include_examples",
            )
            starter_xlsx = export_all_templates_xlsx(include_example_rows=include_examples)
            st.download_button(
                "📥 Download All 8 Templates (.xlsx)",
                data=starter_xlsx,
                file_name="tonoplast_starter_templates.xlsx",
                mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                use_container_width=True,
                key="download_starter_templates_all",
            )
        with c_act2:
            st.download_button(
                "📊 Export Reconciliation Pack (.xlsx)",
                data=client.export_reconciliation_workbook(),
                file_name="tonoplast_reconciliation_pack.xlsx",
                mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                use_container_width=True,
                key="export_reconciliation_import",
            )
        with c_act3:
            if st.button("🧹 Clear Workspace (Empty Plant)", use_container_width=True):
                client.clear_workspace(delete_csvs=True)
                st.success("Workspace cleared to empty schema tables.")
                st.rerun()
        with c_act4:
            if st.button("⚡ Load Demo Batch", use_container_width=True):
                client.load_demo_dataset(extra_asns=480)
                st.success("Loaded demo dataset into workspace.")
                st.rerun()

        checklist_rows = []
        for idx, tbl in enumerate(TEMPLATE_TABLE_ORDER, start=1):
            row_cnt = len(client.tables.get(tbl, ()))
            checklist_rows.append(
                {
                    "Step": idx,
                    "Table": tbl,
                    "Status": f"Loaded ({row_cnt:,} rows)" if row_cnt > 0 else "Empty (0 rows)",
                    "Required Columns": ", ".join(TABLE_SCHEMAS[tbl]["required"]),
                    "Purpose": TABLE_DESCRIPTIONS.get(tbl, ""),
                }
            )
        with st.expander("📋 Recommended Upload Order & Table Status", expanded=False):
            st.dataframe(pd.DataFrame(checklist_rows), use_container_width=True, hide_index=True)

        st.markdown("---")
        st.markdown("#### Upload Supplier Dispatches or Plant Master Files (`.csv`, `.xlsx`)")
        st.caption(
            "Automatically maps vendor column headers (e.g., `Vendor SKU`, `Qty`, `Unit`, `PO No`, `ETA`) "
            "to Tonoplast's canonical schema and immediately recalculates shortages."
        )
        target_table = st.selectbox(
            "Target Table",
            options=list(TEMPLATE_TABLE_ORDER),
            index=len(TEMPLATE_TABLE_ORDER) - 1,
        )
        req_cols = ", ".join(TABLE_SCHEMAS[target_table]["required"])
        st.info(
            f"**{target_table}** — {TABLE_DESCRIPTIONS.get(target_table, '')}\n\n"
            f"Required columns (auto-mapped from common aliases): `{req_cols}`"
        )

        dl1, dl2 = st.columns(2)
        csv_bytes, csv_name, csv_mime = export_table_template(
            target_table,
            fmt="csv",
            include_example_row=include_examples,
        )
        xlsx_bytes, xlsx_name, xlsx_mime = export_table_template(
            target_table,
            fmt="xlsx",
            include_example_row=include_examples,
        )
        with dl1:
            st.download_button(
                f"⬇️ Download {target_table} Template (.csv)",
                data=csv_bytes,
                file_name=csv_name,
                mime=csv_mime,
                use_container_width=True,
            )
        with dl2:
            st.download_button(
                f"⬇️ Download {target_table} Template (.xlsx)",
                data=xlsx_bytes,
                file_name=xlsx_name,
                mime=xlsx_mime,
                use_container_width=True,
            )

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
                    msg = (
                        f"Missing required columns: {', '.join(report.missing_required)}. "
                        f"Mapped so far: {report.mapped_columns}"
                        if report.missing_required
                        else (report.warnings[0] if report.warnings else "File contains zero valid data rows.")
                    )
                    st.error(msg)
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
