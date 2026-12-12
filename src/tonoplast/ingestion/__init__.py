"""CSV and Excel ingestion, schema auto-mapping, and validation for Tonoplast Community."""

from tonoplast.ingestion.loader import (
    TABLE_DESCRIPTIONS,
    TABLE_SCHEMAS,
    TEMPLATE_TABLE_ORDER,
    IngestionReport,
    auto_map_columns,
    export_all_templates_xlsx,
    export_table_template,
    get_template_columns,
    get_template_dataframe,
    load_tabular_file,
    validate_and_prepare_table,
)

__all__ = [
    "TABLE_DESCRIPTIONS",
    "TABLE_SCHEMAS",
    "TEMPLATE_TABLE_ORDER",
    "IngestionReport",
    "auto_map_columns",
    "export_all_templates_xlsx",
    "export_table_template",
    "get_template_columns",
    "get_template_dataframe",
    "load_tabular_file",
    "validate_and_prepare_table",
]
