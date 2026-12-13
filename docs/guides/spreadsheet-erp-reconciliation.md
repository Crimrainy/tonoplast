# Reconciling SAP, Tally & Zoho CSV Exports Without an ERP Overhaul

Most operations teams already have their raw procurement, stock, and dispatch history trapped across incompatible `.csv` and `.xlsx` exports from ERPs (SAP, Oracle, Odoo), accounting tools (TallyPrime, Zoho Books/Inventory), and supplier portals.

Instead of waiting months for custom middleware or API integration approvals, **Tonoplast Community** runs directly on exported spreadsheets in clean empty-plant mode (`TONOPLAST_DEMO_MODE=false`).

---

## Step 1: Boot in Clean Empty-Plant Mode

```bash
# Docker Compose
TONOPLAST_DEMO_MODE=false docker compose up -d
```

Or locally in Python:

```powershell
$env:TONOPLAST_DEMO_MODE = "false"
.\.venv\Scripts\python.exe scripts/entrypoint.py
```

When `TONOPLAST_DEMO_MODE=false`, Tonoplast initializes empty DuckDB schema tables (`0` rows) and preserves partial user uploads without overwriting `data/raw/`.

---

## Step 2: Download Starter Templates & Map Columns Automatically

Download an 8-sheet Excel starter workbook (`00_UPLOAD_GUIDE` + 8 canonical sheets) from **Tab 3 (`3. Import & Templates`)** or the API:

```bash
curl -o tonoplast_starter_templates.xlsx "http://localhost:8000/api/v1/templates?include_examples=true"
```

Recommended upload sequence across `TABLE_SCHEMAS`:
1. `ITEM_MASTER` (internal SKUs, base UOMs, `standard_cost`)
2. `SUPPLIER_MASTER` (vendor directory and supplier date formats)
3. `SUPPLIER_CATALOG_CROSS_REF` (optional vendor SKU aliases)
4. `BILL_OF_MATERIALS` (parent-to-component usages)
5. `WAREHOUSE_INVENTORY_LEDGER` (ERP book balances vs. WMS cycle counts & QA holds)
6. `PURCHASE_ORDER_LINES` (open PO numbers, SKUs, ordered quantities, `unit_price`)
7. `PRODUCTION_SCHEDULES` (active lines, target units, optional burn rates)
8. `ASN_LINES_RAW` (supplier dispatch sheets queued for reconciliation)

Common column names (`Vendor SKU`, `Qty`, `Unit`, `PO No`, `ETA`, `Physical Qty`, `Hold Qty`, `Part No`, `Unit Cost`) are mapped automatically by `auto_map_columns()` in [`loader.py`](https://github.com/tonoplast-labs/tonoplast/blob/main/src/tonoplast/ingestion/loader.py). Missing optional financial or date fields default transparently to `0.0` or blank with explicit warnings.

---

## Step 3: Export Your 5-Sheet Reconciliation Workbook

Once uploaded, export an audit-ready `.xlsx` workbook in one click from **Tab 1**, the sidebar, or the API:

```bash
curl -o tonoplast_reconciliation_pack.xlsx http://localhost:8000/api/v1/export/reconciliation
```

The generated workbook includes:
- `Executive_Summary`: Workspace totals, currency, shortage exposure, phantom stock, and SHA-256 chain verification status
- `ASN_Reconciliation`: Matched vs. raw SKUs, normalized quantities, PO target quantities, `qty_variance`, and operational verdicts
- `True_ATP_&_Phantom_Stock`: Bin-level physical vs. book variance
- `BOM_Starvation_Risks`: Line-level deficits and hours-to-halt
- `SHA256_Audit_Ledger`: Verifiable change history

---

## Step 4: Configure Currency & API Security for Pilot Servers

- **Currency & Locale**: Set `TONOPLAST_CURRENCY_CODE` (`INR`, `USD`, `EUR`, `GBP`), optional `TONOPLAST_CURRENCY_SYMBOL`, `TONOPLAST_TIMEZONE`, and `TONOPLAST_NUMBER_FORMAT` (`auto`, `indian`, `compact`).
- **API Protection**: Set `TONOPLAST_API_KEY` (enforces `Authorization: Bearer <key>` or `X-API-Key: <key>` on `/api/v1/*`) and `TONOPLAST_MAX_UPLOAD_MB` (`25` MB default).
