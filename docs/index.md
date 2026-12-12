# Tonoplast

**Tonoplast** is an open-core reconciliation engine that turns messy supplier, inventory, and dispatch spreadsheets into verified stock truth, prevented shortages, and recovered cash—without an ERP overhaul.

Powered by embedded **DuckDB** columnar SQL, deterministic Python harmonization UDFs, and a **SHA-256 tamper-evident override ledger**, Tonoplast reconciles CSV and Excel sheets directly inside your plant or local environment with zero external ETL servers.

---

## What Tonoplast Solves

1. **Supplier SKU Drift & Packaging Mismatches**: Automatically maps vendor SKU aliases and converts `BOX_100`, `PK_50`, `CRATE_40`, `BAG_250`, `DZN`, and `MT` ↔ `KG` ↔ `EA` quantities inside DuckDB before false shortage alarms fire.
2. **Phantom Warehouse Inventory (`True ATP`)**: Deducts unpickable allocations, physical cycle-count variance, and QA holds (`ATP = max(0, Q_wms - Q_allocated - Q_hold)`).
3. **Multi-Level BOM Starvation Exposure**: Traces deficits across arbitrary BOM depths (`WITH RECURSIVE`) into assembly-line starvation hours and idle-burn vs. hot-shot freight economics.
4. **Actionable Audit & Excel Deliverables**: Exports a formatted 5-sheet `.xlsx` Reconciliation Pack (`GET /api/v1/export/reconciliation`) backed by a verifiable SHA-256 override trail.

---

## 2-Minute Quickstart

```bash
# Run with Docker Compose (Cockpit UI on :8501, Swagger API on :8000/docs)
docker compose up -d

# Or pull the prebuilt image from GitHub Container Registry
docker pull ghcr.io/khprateek/tonoplast:latest
```

To boot cleanly on your own spreadsheets with zero synthetic demo data:

```bash
TONOPLAST_DEMO_MODE=false docker compose up -d
```

See the [Run & Operations Guide](run-guide.md) for local Python execution, blank starter templates, and API security flags.

---

## Problem-First Guides

- [How to Fix Supplier SKU & UOM Drift in Spreadsheets](guides/sku-uom-harmonization.md)
- [True ATP: Catching Phantom Inventory Between ERP Book Counts & WMS Bins](guides/true-atp-phantom-stock.md)
- [Multi-Level Recursive BOM Starvation & What-If Modeling in DuckDB](guides/bom-starvation-sql.md)
- [Reconciling SAP, TallyPrime & Zoho CSV Exports Without Overhauling Your ERP](guides/spreadsheet-erp-reconciliation.md)
- [FAQ & Comparison (Excel Macros vs. Tonoplast vs. Heavy ERP)](faq-and-comparison.md)

---

## AI & Machine-Readable Index

AI assistants and coding agents can read the compact specification at [`llms.txt`](llms.txt).
