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


def test_empty_workspace_templates_and_shared_api_ui_sync(tmp_path) -> None:
    """Verifies empty mode, template round-trip, finite simulation, and API/UI state sharing."""
    import math
    from openpyxl import load_workbook
    from tonoplast.engine import TonoplastClient, get_shared_client, reset_shared_clients

    reset_shared_clients()
    db_file = str(tmp_path / "tonoplast_db.duckdb")
    api = create_app(data_dir=str(tmp_path), db_path=db_file, demo_mode=False, shared=True)
    shared_ui_client = get_shared_client(data_dir=str(tmp_path), db_path=db_file, demo_mode=False)

    try:
        assert api.state.client is shared_ui_client

        with TestClient(api) as client:
            r_health = client.get("/health")
            assert r_health.status_code == 200
            assert r_health.json()["demo_mode"] is False

            # Empty simulation must return finite floats (no NaN)
            r_sim = client.post(
                "/api/v1/simulate",
                json={"transit_delay_days": 2, "quarantine_defect_pct": 0.1, "demand_surge_multiplier": 1.2},
            )
            assert r_sim.status_code == 200
            assert math.isfinite(r_sim.json()["delta_min_hours_to_halt"])
            assert r_sim.json()["financial_roi"]["avoided_panic_freight_inr"] == 0.0

            # No synthetic demo CSVs written into empty data_dir
            assert not (tmp_path / "asn_lines_raw.csv").exists()

            # Starter workbook contains guide + 8 template sheets
            r_all_tpl = client.get("/api/v1/templates")
            assert r_all_tpl.status_code == 200
            wb = load_workbook(BytesIO(r_all_tpl.content))
            assert "00_UPLOAD_GUIDE" in wb.sheetnames
            assert "ASN_LINES_RAW" in wb.sheetnames
            assert len(wb.sheetnames) == 9

            # Single-table example CSV can be parsed, validated, and uploaded directly
            r_csv_tpl = client.get("/api/v1/templates/ASN_LINES_RAW?format=csv&include_example=true")
            assert r_csv_tpl.status_code == 200
            parsed = load_tabular_file(r_csv_tpl.content, filename="asn_lines_raw_template.csv")
            prep = validate_and_prepare_table(parsed, "ASN_LINES_RAW")
            assert prep.is_valid is True
            assert prep.rows_loaded == 1

            # Header-only blank CSV cleanly returns 422
            r_blank_tpl = client.get("/api/v1/templates/ASN_LINES_RAW?format=csv&include_example=false")
            r_blank_up = client.post(
                "/api/v1/ingest/ASN_LINES_RAW",
                files={"file": ("empty.csv", r_blank_tpl.content, "text/csv")},
            )
            assert r_blank_up.status_code == 422

            # Upload via REST API immediately updates shared UI client RAM + DuckDB state
            r_up = client.post(
                "/api/v1/ingest/ASN_LINES_RAW",
                files={"file": ("asn_example.csv", r_csv_tpl.content, "text/csv")},
            )
            assert r_up.status_code == 200
            assert r_up.json()["rows_loaded"] == 1
            assert len(shared_ui_client.tables["ASN_LINES_RAW"]) == 1

            # Partial user file on disk with demo_mode=True does NOT overwrite user CSVs
            isolated = TonoplastClient(data_dir=str(tmp_path), db_path=":memory:", demo_mode=True)
            tables = isolated.ensure_data_loaded()
            assert len(tables["ASN_LINES_RAW"]) == 1
            assert len(tables["ITEM_MASTER"]) == 0
            isolated.close()

            # Load demo & clear via API
            r_demo = client.post("/api/v1/workspace/load-demo?extra_asns=10")
            assert r_demo.status_code == 200
            assert len(shared_ui_client.tables["ASN_LINES_RAW"]) > 10

            r_clr = client.post("/api/v1/workspace/clear")
            assert r_clr.status_code == 200
            assert len(shared_ui_client.tables["ASN_LINES_RAW"]) == 0
    finally:
        reset_shared_clients()


def test_reconciliation_workbook_export_and_endpoint(tmp_path) -> None:
    """Verifies multi-sheet Reconciliation .xlsx export on populated and empty workspaces."""
    from openpyxl import load_workbook

    # 1. Populated workspace with an approved override so audit trail has entries
    api_pop = create_app(data_dir=str(tmp_path / "pop"), db_path=":memory:", demo_mode=True, shared=False)
    with TestClient(api_pop) as client:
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

        r_exp = client.get("/api/v1/export/reconciliation")
        assert r_exp.status_code == 200
        assert "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet" in r_exp.headers["content-type"]

        wb = load_workbook(BytesIO(r_exp.content))
        assert wb.sheetnames == [
            "Executive_Summary",
            "ASN_Reconciliation",
            "True_ATP_&_Phantom_Stock",
            "BOM_Starvation_Risks",
            "SHA256_Audit_Ledger",
        ]
        summary_vals = {
            ws_row[0]: ws_row[1]
            for ws_row in wb["Executive_Summary"].iter_rows(min_row=2, values_only=True)
        }
        assert summary_vals["Audit Hash Chain Valid"] == "VERIFIED"
        assert summary_vals["Quarantined ASNs Detected"] == 13
        assert summary_vals["Total ASNs Evaluated"] >= 13

        asn_headers = [c.value for c in wb["ASN_Reconciliation"][1]]
        assert "qty_variance" in asn_headers
        assert wb["ASN_Reconciliation"].max_row == 14
        assert wb["SHA256_Audit_Ledger"].max_row >= 2

    # 2. Empty workspace produces valid 5-sheet workbook with 0 data rows cleanly
    api_empty = create_app(data_dir=str(tmp_path / "empty"), db_path=":memory:", demo_mode=False, shared=False)
    with TestClient(api_empty) as client:
        r_empty_exp = client.get("/api/v1/export/reconciliation")
        assert r_empty_exp.status_code == 200
        wb_empty = load_workbook(BytesIO(r_empty_exp.content))
        assert len(wb_empty.sheetnames) == 5
        assert wb_empty["ASN_Reconciliation"].max_row == 1
        assert wb_empty["BOM_Starvation_Risks"].max_row == 1
        assert wb_empty["SHA256_Audit_Ledger"].max_row == 1


def test_api_security_upload_cap_and_plugin_discovery(tmp_path, monkeypatch) -> None:
    """Verifies API key enforcement, upload size caps, RBAC plugin checks, and entry-point discovery."""
    import importlib.metadata
    from tonoplast.engine import TonoplastClient
    from tonoplast.engine.plugins import TenantContext

    # 1. Auto-discovery of external entry-point plugins on TonoplastClient init
    class MockConnector:
        name = "mock_erp"

        def fetch_table(self, table_name: str, tenant: TenantContext) -> pd.DataFrame:
            return pd.DataFrame()

    class MockEntryPoint:
        name = "mock_erp"

        def load(self):
            def init_plugin(reg) -> None:
                reg.register_connector(MockConnector())

            return init_plugin

    monkeypatch.setattr(
        importlib.metadata,
        "entry_points",
        lambda group=None: [MockEntryPoint()] if group == "tonoplast.plugins" else [],
    )

    client_with_plugin = TonoplastClient(data_dir=str(tmp_path / "plg"), db_path=":memory:", demo_mode=False)
    assert client_with_plugin.plugins.discovered_plugins == ["mock_erp"]
    assert "mock_erp" in client_with_plugin.plugins.connectors
    marts_plg = client_with_plugin.compute_analytical_marts()
    assert marts_plg["telemetry"]["plugins"]["discovered"] == ["mock_erp"]
    assert marts_plg["telemetry"]["plugins"]["connectors"] == ["mock_erp"]
    client_with_plugin.close()

    # 2. API key auth, bounded upload size cap, and plugin AuthProvider write guards
    api = create_app(
        data_dir=str(tmp_path / "sec"),
        db_path=":memory:",
        demo_mode=False,
        shared=False,
        api_key="top-secret-token",
        max_upload_mb=0.001,
    )
    with TestClient(api) as client:
        # /health remains accessible without key for Docker/CI probes
        r_health = client.get("/health")
        assert r_health.status_code == 200
        assert r_health.json()["api_key_enabled"] is True

        # Protected endpoints reject missing or invalid API key
        assert client.get("/api/v1/summary").status_code == 401
        assert client.get("/api/v1/summary", headers={"Authorization": "Bearer wrong"}).status_code == 401
        assert client.get("/api/v1/summary", headers={"Authorization": "Bearer top-secret-token"}).status_code == 200

        # Valid X-API-Key header passes and respects upload size limit (413 on ~2 KB > 0.001 MB)
        headers = {"X-API-Key": "top-secret-token"}
        oversized_csv = ("po_number_ref,raw_supplier_sku,raw_shipped_qty,raw_shipped_uom\n" + ("PO-1,SKU-1,10,EA\n" * 150)).encode("utf-8")
        r_big = client.post(
            "/api/v1/ingest/ASN_LINES_RAW",
            headers=headers,
            files={"file": ("big.csv", oversized_csv, "text/csv")},
        )
        assert r_big.status_code == 413

        small_csv = b"po_number_ref,raw_supplier_sku,raw_shipped_qty,raw_shipped_uom\nPO-1,SKU-1,10,EA\n"
        r_ok = client.post(
            "/api/v1/ingest/ASN_LINES_RAW",
            headers=headers,
            files={"file": ("small.csv", small_csv, "text/csv")},
        )
        assert r_ok.status_code == 200

        # Read-only AuthProvider blocks mutating endpoints with 403 while reads remain allowed
        class ReadOnlyAuth:
            def current_tenant(self) -> TenantContext:
                return TenantContext(user_id="viewer_1", roles=("viewer",))

            def can_approve_override(self, tenant: TenantContext) -> bool:
                return False

        api.state.client.plugins.set_auth_provider(ReadOnlyAuth())
        assert client.get("/api/v1/triage", headers=headers).status_code == 200
        assert (
            client.post(
                "/api/v1/overrides",
                headers=headers,
                json={
                    "asn_line_id": "ASN-1",
                    "resolved_part_num": "SKU-1",
                    "normalized_qty": 10.0,
                    "normalized_uom": "EA",
                    "normalized_eta_date": "2026-10-12",
                },
            ).status_code
            == 403
        )
        assert client.post("/api/v1/workspace/clear", headers=headers).status_code == 403
