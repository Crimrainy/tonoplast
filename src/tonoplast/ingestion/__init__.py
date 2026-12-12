"""CSV and Excel ingestion, schema auto-mapping, and validation for Tonoplast Community."""

from tonoplast.ingestion.loader import (
    TABLE_SCHEMAS,
    IngestionReport,
    auto_map_columns,
    load_tabular_file,
    validate_and_prepare_table,
)

__all__ = [
    "TABLE_SCHEMAS",
    "IngestionReport",
    "auto_map_columns",
    "load_tabular_file",
    "validate_and_prepare_table",
]
