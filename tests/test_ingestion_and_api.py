"""Tests for CSV/Excel Ingestion Pipeline and FastAPI REST API."""

from __future__ import annotations

from io import BytesIO
from fastapi.testclient import TestClient
import pandas as pd

from tonoplast.api.server import create_app
from tonoplast.ingestion import load_tabular_file, validate_and_prepare_table


def test_csv_and_excel_ingestion_auto_mapping(tmp_path) -> None:
    # 1. Messy CSV supplier dispatch headers
    csv_bytes = (
        "Dispatch No,PO No,Vendor SKU,Shipped Qty,Unit,ETA\n"
        "ASN-CSV-1,PO-2026-8801,6204ZZ,10,BOX_100,2026-10-12\n"
    ).encode("utf-8")
    raw_csv = load_tabular_file(csv_bytes, filename="supplier_asn.csv")
    rep_csv = validate_and_prepare_table(raw_csv, "ASN_LINES_RAW")
    assert rep_csv.is_valid is True
    assert rep_csv.rows_loaded == 1
    assert rep_csv.dataframe.iloc[0]["po_number_ref"] == "PO-2026-8801"
    assert rep_csv.dataframe.iloc[0]["raw_shipped_uom"] == "BOX_100"

    # 2. Excel (.xlsx) upload via openpyxl
    xlsx_path = tmp_path / "inventory.xlsx"
    pd.DataFrame(
        [
            {"SKU": "ENG-BRG-6204-01", "Physical Qty": 500, "Hold Qty": 25},
        ]
    ).to_excel(xlsx_path, index=False, engine="openpyxl")
    raw_xlsx = load_tabular_file(xlsx_path)
    rep_xlsx = validate_and_prepare_table(raw_xlsx, "WAREHOUSE_INVENTORY_LEDGER")
    assert rep_xlsx.is_valid is True
    assert rep_xlsx.dataframe.iloc[0]["wms_physical_counted_qty"] == 500.0
    assert rep_xlsx.dataframe.iloc[0]["quality_hold_qty"] == 25.0

    # 3. Missing required column fails cleanly
    bad_df = pd.DataFrame([{"foo": 1}])
    bad_rep = validate_and_prepare_table(bad_df, "ASN_LINES_RAW")
    assert bad_rep.is_valid is False
    assert "po_number_ref" in bad_rep.missing_required


def test_rest_api_endpoints_and_multipart_upload(tmp_path) -> None:
    api = create_app(data_dir=str(tmp_path), db_path=":memory:")
    with TestClient(api) as client:
        r_health = client.get("/health")
        assert r_health.status_code == 200
        assert r_health.json()["engine_mode"] == "DUCKDB_EMBEDDED"

        r_sum = client.get("/api/v1/summary")
        assert r_sum.status_code == 200
        assert r_sum.json()["financial_roi"]["net_risk_inr"] == 52905000.0

        r_tri = client.get("/api/v1/triage")
        assert r_tri.status_code == 200
        assert r_tri.json()["count"] == 13

        r_sim = client.post(
            "/api/v1/simulate",
            json={"transit_delay_days": 3, "quarantine_defect_pct": 0.2, "demand_surge_multiplier": 1.25},
        )
        assert r_sim.status_code == 200
        assert r_sim.json()["delta_net_risk_inr"] > 0
        assert len(r_sim.json()["waterfall"]) == 5

        r_harm = client.post(
            "/api/v1/harmonize/check",
            json={
                "raw_sku": "6204ZZ",
                "po_part_num": "ENG-BRG-6204-01",
                "raw_qty": 22,
                "raw_uom": "BOX_100",
                "target_uom": "EA",
                "raw_eta_date": "12/10/2026",
                "supplier_date_fmt": "DD/MM/YYYY",
            },
        )
        assert r_harm.status_code == 200
        body = r_harm.json()
        assert body["resolved_part_num"] == "ENG-BRG-6204-01"
        assert body["normalized_qty"] == 2200.0
        assert body["parsed_eta_date"] == "2026-10-12"

        # Upload XLSX catalog via API
        buf = BytesIO()
        pd.DataFrame(
            [{"Vendor ID": "SUP-T2-206", "Vendor SKU": "API-INJ-99", "SKU": "ENG-INJ-PZO-22"}]
        ).to_excel(buf, index=False, engine="openpyxl")
        buf.seek(0)
        r_up = client.post(
            "/api/v1/ingest/SUPPLIER_CATALOG_CROSS_REF",
            files={"file": ("catalog.xlsx", buf.getvalue(), "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")},
        )
        assert r_up.status_code == 200
        assert r_up.json()["rows_loaded"] == 1

        # Override commit & audit check
        r_ov = client.post(
            "/api/v1/overrides",
            json={
                "asn_line_id": "ASN-L-9011",
                "resolved_part_num": "AXL-HUB-DUC-14",
                "normalized_qty": 600.0,
                "normalized_uom": "EA",
                "normalized_eta_date": "2026-10-12",
            },
        )
        assert r_ov.status_code == 200
        r_aud = client.get("/api/v1/audit")
        assert r_aud.status_code == 200
        assert r_aud.json()["chain_valid"] is True
