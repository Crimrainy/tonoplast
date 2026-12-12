"""Tab 3: CSV/Excel Data Import, Column Auto-Mapping & Starter Templates."""

from __future__ import annotations

from pathlib import Path
import pandas as pd
import streamlit as st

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
    """Renders Tab 3: Guided CSV/Excel Templates, Column Mapping & Validation Warnings."""
    del marts, project_root
    st.subheader("Import Data & Starter Templates")
    st.caption(
        "Upload your own CSV or Excel spreadsheets. Tonoplast automatically maps common header aliases "
        "and reports any omitted optional fields transparently before committing rows."
    )

    c_opt, c_dl_all, c_clear = st.columns([1.5, 1.3, 0.9], vertical_alignment="center")
    with c_opt:
        include_examples = st.checkbox(
            "Include 1 sample row in downloaded templates",
            value=True,
            key="template_include_examples",
        )
    with c_dl_all:
        starter_xlsx = export_all_templates_xlsx(include_example_rows=include_examples)
        st.download_button(
            "Download Starter Workbook (.xlsx)",
            data=starter_xlsx,
            file_name="tonoplast_starter_templates.xlsx",
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            use_container_width=True,
            key="download_starter_templates_all",
        )
    with c_clear:
        if st.button("Clear Workspace", use_container_width=True, key="import_clear_btn"):
            client.clear_workspace(delete_csvs=True)
            st.success("Workspace reset to empty schema.")
            st.rerun()

    checklist_rows = []
    for idx, tbl in enumerate(TEMPLATE_TABLE_ORDER, start=1):
        row_cnt = len(client.tables.get(tbl, ()))
        checklist_rows.append(
            {
                "Order": idx,
                "Table": tbl,
                "Loaded Rows": row_cnt,
                "Required Columns": ", ".join(TABLE_SCHEMAS[tbl]["required"]),
                "Description": TABLE_DESCRIPTIONS.get(tbl, ""),
            }
        )
    with st.expander("Workspace Table Checklist & Upload Order", expanded=True):
        st.dataframe(pd.DataFrame(checklist_rows), use_container_width=True, hide_index=True)

    st.markdown("---")
    target_table = st.selectbox(
        "Target Table for Upload or Template Download",
        options=list(TEMPLATE_TABLE_ORDER),
        index=len(TEMPLATE_TABLE_ORDER) - 1,
    )
    req_cols = ", ".join(TABLE_SCHEMAS[target_table]["required"])
    st.info(
        f"**{target_table}** — {TABLE_DESCRIPTIONS.get(target_table, '')}\n\n"
        f"Required columns: `{req_cols}`"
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
            f"Download {target_table} (.csv)",
            data=csv_bytes,
            file_name=csv_name,
            mime=csv_mime,
            use_container_width=True,
        )
    with dl2:
        st.download_button(
            f"Download {target_table} (.xlsx)",
            data=xlsx_bytes,
            file_name=xlsx_name,
            mime=xlsx_mime,
            use_container_width=True,
        )

    uploaded = st.file_uploader(
        "Upload CSV or Excel File",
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
                    f"Mapped columns: {report.mapped_columns}"
                    if report.missing_required
                    else (report.warnings[0] if report.warnings else "File contains zero valid data rows.")
                )
                st.error(msg)
            else:
                st.success(
                    f"Validated {report.rows_loaded:,} row(s) for `{report.table_name}`. "
                    f"Column mapping: {report.mapped_columns}"
                )
                for warn_msg in report.warnings:
                    st.warning(warn_msg)
                st.dataframe(report.dataframe.head(25), use_container_width=True, hide_index=True)
                if st.button(f"Import {report.rows_loaded:,} Rows into {report.table_name}", type="primary"):
                    count = client.ingest_table(report.table_name, report.dataframe)
                    st.success(f"Imported {count:,} rows into `{client.schema}.{report.table_name}`.")
                    st.rerun()
        except Exception as exc:
            st.error(f"Could not read file: {exc}")
