"""
CSV and Excel ingestion pipeline with column auto-mapping and schema validation.

Enables plants using Tonoplast Community to upload supplier dispatch sheets (ASN CSV/XLSX),
purchase order exports, warehouse cycle counts, BOMs, item masters, and schedules without
requiring proprietary ERP connectors.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from io import BytesIO
from pathlib import Path
import re
from typing import Any, BinaryIO, Dict, List, Tuple
import pandas as pd


TABLE_SCHEMAS: Dict[str, Dict[str, Any]] = {
    "ASN_LINES_RAW": {
        "required": ["po_number_ref", "raw_supplier_sku", "raw_shipped_qty", "raw_shipped_uom"],
        "defaults": {
            "asn_line_id": lambda i: f"ASN-UPL-{i + 1:05d}",
            "asn_number": lambda i: f"ASN-BATCH-{i + 1:05d}",
            "supplier_id": "SUP-UNKNOWN",
            "po_line_number_ref": 1,
            "raw_shipment_date": lambda _: datetime.now().strftime("%Y-%m-%d"),
            "raw_eta_date": lambda _: datetime.now().strftime("%Y-%m-%d"),
            "carrier_name": "Standard Carrier",
            "vehicle_lorry_no": "N/A",
            "source_format": "CSV_XLSX_UPLOAD",
            "legacy_etl_status": "QUARANTINED",
            "anomaly_type": "SUPPLIER_DISPATCH_UPLOAD",
            "ingested_at": lambda _: datetime.now(),
        },
        "aliases": {
            "asn_line_id": ["asn_line_id", "line_id", "dispatch_line_id"],
            "asn_number": ["asn_number", "asn_no", "asn", "dispatch_no", "shipment_id", "waybill"],
            "supplier_id": ["supplier_id", "vendor_id", "vendor_code", "supplier_code"],
            "po_number_ref": ["po_number_ref", "po_number", "po_no", "po", "purchase_order"],
            "po_line_number_ref": ["po_line_number_ref", "po_line", "line_number", "line_no"],
            "raw_supplier_sku": ["raw_supplier_sku", "supplier_sku", "vendor_sku", "part_number", "sku", "item_code"],
            "raw_shipped_qty": ["raw_shipped_qty", "shipped_qty", "qty", "quantity", "dispatch_qty"],
            "raw_shipped_uom": ["raw_shipped_uom", "shipped_uom", "uom", "unit", "pack_unit"],
            "raw_shipment_date": ["raw_shipment_date", "ship_date", "dispatch_date"],
            "raw_eta_date": ["raw_eta_date", "eta_date", "eta", "expected_delivery", "delivery_date"],
            "carrier_name": ["carrier_name", "carrier", "transporter", "logistics_partner"],
            "vehicle_lorry_no": ["vehicle_lorry_no", "vehicle_no", "truck_no", "lorry_no"],
            "source_format": ["source_format", "channel", "format"],
            "legacy_etl_status": ["legacy_etl_status", "erp_status", "etl_status"],
            "anomaly_type": ["anomaly_type", "defect_type", "reason"],
        },
    },
    "ITEM_MASTER": {
        "required": ["internal_part_num", "part_description", "base_uom"],
        "defaults": {
            "part_category": "GENERAL",
            "standard_pack_size_ea": 1.0,
            "unit_weight_kg": 1.0,
            "standard_cost_inr": 100.0,
            "safety_stock_qty": 0.0,
            "planned_lead_time_days": 7.0,
            "criticality_class": "B",
        },
        "aliases": {
            "internal_part_num": ["internal_part_num", "part_num", "part_no", "sku", "material_code"],
            "part_description": ["part_description", "description", "part_name", "material_desc"],
            "part_category": ["part_category", "category", "commodity"],
            "base_uom": ["base_uom", "uom", "base_unit", "unit"],
            "standard_pack_size_ea": ["standard_pack_size_ea", "pack_size", "std_pack"],
            "unit_weight_kg": ["unit_weight_kg", "weight_kg", "unit_weight"],
            "standard_cost_inr": ["standard_cost_inr", "unit_cost", "standard_cost", "cost"],
            "safety_stock_qty": ["safety_stock_qty", "safety_stock"],
            "planned_lead_time_days": ["planned_lead_time_days", "lead_time_days", "lead_time"],
            "criticality_class": ["criticality_class", "abc_class", "criticality"],
        },
    },
    "BILL_OF_MATERIALS": {
        "required": ["parent_part_num", "component_part_num", "qty_per_assembly"],
        "defaults": {
            "bom_id": lambda i: f"BOM-UPL-{i + 1:05d}",
            "scrap_allowance_pct": 0.0,
            "bom_level": 1,
            "assembly_station_code": "STN-MAIN",
        },
        "aliases": {
            "bom_id": ["bom_id", "id"],
            "parent_part_num": ["parent_part_num", "parent_sku", "parent_part", "assembly_part"],
            "component_part_num": ["component_part_num", "component_sku", "child_part", "component"],
            "qty_per_assembly": ["qty_per_assembly", "qty_per", "bom_qty", "usage_qty"],
            "scrap_allowance_pct": ["scrap_allowance_pct", "scrap_pct", "scrap"],
            "bom_level": ["bom_level", "level"],
            "assembly_station_code": ["assembly_station_code", "station", "work_center"],
        },
    },
    "PURCHASE_ORDER_LINES": {
        "required": ["po_number", "internal_part_num", "ordered_qty"],
        "defaults": {
            "po_line_id": lambda i: f"PO-UPL-{i + 1:05d}",
            "line_number": 1,
            "supplier_id": "SUP-UNKNOWN",
            "ordered_uom": "EA",
            "unit_price_inr": 100.0,
            "order_date": lambda _: datetime.now().strftime("%Y-%m-%d"),
            "promised_delivery_date": lambda _: datetime.now().strftime("%Y-%m-%d"),
            "po_line_status": "OPEN",
        },
        "aliases": {
            "po_line_id": ["po_line_id"],
            "po_number": ["po_number", "po_no", "po"],
            "line_number": ["line_number", "po_line", "line_no"],
            "supplier_id": ["supplier_id", "vendor_id"],
            "internal_part_num": ["internal_part_num", "part_num", "sku", "material_code"],
            "ordered_qty": ["ordered_qty", "order_qty", "qty"],
            "ordered_uom": ["ordered_uom", "uom", "unit"],
            "unit_price_inr": ["unit_price_inr", "unit_price", "price"],
            "order_date": ["order_date"],
            "promised_delivery_date": ["promised_delivery_date", "promised_date", "due_date"],
            "po_line_status": ["po_line_status", "status"],
        },
    },
    "WAREHOUSE_INVENTORY_LEDGER": {
        "required": ["internal_part_num", "wms_physical_counted_qty"],
        "defaults": {
            "ledger_id": lambda i: f"INV-UPL-{i + 1:05d}",
            "facility_code": "PLANT-1-STORE",
            "storage_bin_id": "BIN-DEFAULT",
            "erp_system_on_hand_qty": 0.0,
            "allocated_to_prod_qty": 0.0,
            "quality_hold_qty": 0.0,
            "last_cycle_count_ts": lambda _: datetime.now(),
        },
        "aliases": {
            "ledger_id": ["ledger_id"],
            "facility_code": ["facility_code", "plant", "warehouse"],
            "storage_bin_id": ["storage_bin_id", "bin_id", "bin", "location"],
            "internal_part_num": ["internal_part_num", "part_num", "sku", "material_code"],
            "erp_system_on_hand_qty": ["erp_system_on_hand_qty", "erp_on_hand", "book_qty"],
            "wms_physical_counted_qty": ["wms_physical_counted_qty", "physical_qty", "wms_qty", "counted_qty"],
            "allocated_to_prod_qty": ["allocated_to_prod_qty", "allocated_qty", "reserved_qty"],
            "quality_hold_qty": ["quality_hold_qty", "hold_qty", "quarantine_qty"],
        },
    },
    "PRODUCTION_SCHEDULES": {
        "required": ["assembly_line_id", "parent_part_num", "planned_output_units", "finished_unit_value_inr"],
        "defaults": {
            "schedule_id": lambda i: f"SCH-UPL-{i + 1:04d}",
            "assembly_line_name": lambda i: f"Assembly Line {i + 1}",
            "scheduled_start_ts": lambda _: datetime.now(),
            "scheduled_end_ts": lambda _: datetime.now(),
            "downtime_burn_rate_inr_hr": 500000.0,
            "schedule_status": "SCHEDULED_ACTIVE",
        },
        "aliases": {
            "schedule_id": ["schedule_id"],
            "assembly_line_id": ["assembly_line_id", "line_id", "line"],
            "assembly_line_name": ["assembly_line_name", "line_name"],
            "parent_part_num": ["parent_part_num", "parent_sku", "finished_sku", "product_sku"],
            "planned_output_units": ["planned_output_units", "planned_units", "target_qty"],
            "finished_unit_value_inr": ["finished_unit_value_inr", "unit_value", "sales_price"],
            "downtime_burn_rate_inr_hr": ["downtime_burn_rate_inr_hr", "burn_rate_hr", "downtime_cost_hr"],
            "schedule_status": ["schedule_status", "status"],
        },
    },
    "SUPPLIER_MASTER": {
        "required": ["supplier_id", "supplier_name"],
        "defaults": {
            "tier_level": "TIER_2",
            "industrial_cluster": "LOCAL",
            "state_code": "NA",
            "integration_channel": "CSV_UPLOAD",
            "default_date_format": "YYYY-MM-DD",
            "historical_otd_rate": 0.85,
            "avg_lead_time_drift_days": 2.0,
        },
        "aliases": {
            "supplier_id": ["supplier_id", "vendor_id", "vendor_code"],
            "supplier_name": ["supplier_name", "vendor_name", "name"],
            "tier_level": ["tier_level", "tier"],
            "industrial_cluster": ["industrial_cluster", "cluster", "region"],
            "state_code": ["state_code", "state"],
            "integration_channel": ["integration_channel", "channel"],
            "default_date_format": ["default_date_format", "date_format"],
            "historical_otd_rate": ["historical_otd_rate", "otd_rate"],
            "avg_lead_time_drift_days": ["avg_lead_time_drift_days", "lead_time_drift"],
        },
    },
    "SUPPLIER_CATALOG_CROSS_REF": {
        "required": ["supplier_id", "supplier_part_num", "internal_part_num"],
        "defaults": {
            "cross_ref_id": lambda i: f"XREF-UPL-{i + 1:05d}",
            "clean_supplier_part_num": "",
            "mapping_confidence": 0.95,
            "is_active": True,
            "effective_date": lambda _: datetime.now().strftime("%Y-%m-%d"),
        },
        "aliases": {
            "cross_ref_id": ["cross_ref_id"],
            "supplier_id": ["supplier_id", "vendor_id"],
            "supplier_part_num": ["supplier_part_num", "vendor_sku", "raw_supplier_sku"],
            "clean_supplier_part_num": ["clean_supplier_part_num"],
            "internal_part_num": ["internal_part_num", "part_num", "sku"],
            "mapping_confidence": ["mapping_confidence", "confidence"],
            "is_active": ["is_active", "active"],
        },
    },
}


@dataclass
class IngestionReport:
    """Structured result of parsing, mapping, and validating an inbound file."""

    table_name: str
    rows_loaded: int
    mapped_columns: Dict[str, str]
    missing_required: List[str] = field(default_factory=list)
    warnings: List[str] = field(default_factory=list)
    dataframe: pd.DataFrame = field(default_factory=pd.DataFrame)

    @property
    def is_valid(self) -> bool:
        return len(self.missing_required) == 0 and self.rows_loaded > 0


def _normalize_header(col: str) -> str:
    return re.sub(r"[^a-z0-9]+", "_", str(col).strip().lower()).strip("_")


def load_tabular_file(source: str | Path | bytes | BinaryIO, filename: str | None = None) -> pd.DataFrame:
    """Loads a CSV or Excel (.xlsx/.xlsm) file into a Pandas DataFrame."""
    name = (filename or (str(source) if isinstance(source, (str, Path)) else "upload.csv")).lower()
    if name.endswith((".xlsx", ".xlsm", ".xls")):
        if isinstance(source, bytes):
            return pd.read_excel(BytesIO(source), engine="openpyxl")
        return pd.read_excel(source, engine="openpyxl")

    if isinstance(source, bytes):
        for enc in ("utf-8", "utf-8-sig", "latin-1"):
            try:
                return pd.read_csv(BytesIO(source), encoding=enc)
            except UnicodeDecodeError:
                continue
        return pd.read_csv(BytesIO(source))

    for enc in ("utf-8", "utf-8-sig", "latin-1"):
        try:
            return pd.read_csv(source, encoding=enc)
        except UnicodeDecodeError:
            continue
    return pd.read_csv(source)


def auto_map_columns(
    df: pd.DataFrame,
    target_table: str,
    explicit_mapping: Dict[str, str] | None = None,
) -> Tuple[pd.DataFrame, Dict[str, str]]:
    """Renames input columns to canonical Tonoplast schema columns using aliases and overrides."""
    schema = TABLE_SCHEMAS.get(target_table.upper())
    if not schema:
        raise ValueError(f"Unsupported target table '{target_table}'")

    alias_lookup: Dict[str, str] = {}
    for canonical_col, aliases in schema["aliases"].items():
        alias_lookup[_normalize_header(canonical_col)] = canonical_col
        for al in aliases:
            alias_lookup[_normalize_header(al)] = canonical_col

    rename_map: Dict[str, str] = {}
    for orig_col in df.columns:
        if explicit_mapping and orig_col in explicit_mapping:
            rename_map[orig_col] = explicit_mapping[orig_col]
            continue
        norm = _normalize_header(str(orig_col))
        if norm in alias_lookup:
            rename_map[orig_col] = alias_lookup[norm]

    mapped_df = df.rename(columns=rename_map).copy()
    return mapped_df, rename_map


def validate_and_prepare_table(
    raw_df: pd.DataFrame,
    target_table: str,
    explicit_mapping: Dict[str, str] | None = None,
) -> IngestionReport:
    """Maps columns, checks required fields, populates defaults, and cleans numeric/key types."""
    table_key = target_table.upper()
    if table_key not in TABLE_SCHEMAS:
        raise ValueError(f"Unsupported target table '{target_table}'")

    schema = TABLE_SCHEMAS[table_key]
    df, rename_map = auto_map_columns(raw_df, table_key, explicit_mapping=explicit_mapping)
    missing = [col for col in schema["required"] if col not in df.columns]
    warnings: List[str] = []

    if missing:
        return IngestionReport(
            table_name=table_key,
            rows_loaded=0,
            mapped_columns=rename_map,
            missing_required=missing,
            warnings=[f"Missing required column(s): {', '.join(missing)}"],
            dataframe=pd.DataFrame(),
        )

    for col, default_val in schema["defaults"].items():
        if col not in df.columns:
            if callable(default_val):
                df[col] = [default_val(idx) for idx in range(len(df))]
            else:
                df[col] = default_val
        else:
            if callable(default_val):
                mask = df[col].isna()
                if mask.any():
                    df.loc[mask, col] = [default_val(idx) for idx in range(int(mask.sum()))]
            else:
                df[col] = df[col].fillna(default_val)

    if table_key == "ASN_LINES_RAW":
        df["raw_shipped_qty"] = pd.to_numeric(
            df["raw_shipped_qty"].astype(str).str.replace(",", "").str.strip(), errors="coerce"
        ).fillna(0.0)
        df["po_line_number_ref"] = pd.to_numeric(df["po_line_number_ref"], errors="coerce").fillna(1).astype(int)
        df["raw_supplier_sku"] = df["raw_supplier_sku"].astype(str).str.strip()
        df["raw_shipped_uom"] = df["raw_shipped_uom"].astype(str).str.strip().str.upper()

    if table_key == "SUPPLIER_CATALOG_CROSS_REF":
        clean_mask = df["clean_supplier_part_num"].astype(str).str.strip() == ""
        if clean_mask.any():
            df.loc[clean_mask, "clean_supplier_part_num"] = (
                df.loc[clean_mask, "supplier_part_num"]
                .astype(str)
                .str.upper()
                .str.replace(r"[^A-Z0-9]", "", regex=True)
            )

    if table_key == "WAREHOUSE_INVENTORY_LEDGER":
        for num_col in (
            "erp_system_on_hand_qty",
            "wms_physical_counted_qty",
            "allocated_to_prod_qty",
            "quality_hold_qty",
        ):
            df[num_col] = pd.to_numeric(df[num_col], errors="coerce").fillna(0.0)
        if (df["erp_system_on_hand_qty"] == 0).all() and (df["wms_physical_counted_qty"] > 0).any():
            df["erp_system_on_hand_qty"] = df["wms_physical_counted_qty"]
            warnings.append("erp_system_on_hand_qty defaulted to wms_physical_counted_qty.")

    return IngestionReport(
        table_name=table_key,
        rows_loaded=len(df),
        mapped_columns=rename_map,
        missing_required=[],
        warnings=warnings,
        dataframe=df,
    )
