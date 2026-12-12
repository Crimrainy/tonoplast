<h1 align="center">Tonoplast</h1>

<div align="center">
  <br>
  <img src="assets/logo.png" alt="Tonoplast Logo" width="110" />
  <br><br>
  <p><b>Open-Core Operational Reconciliation, SKU/UOM Harmonization &amp; BOM Shortage-Risk Engine</b></p>
  <p>
    <a href="https://khprateek.github.io/tonoplast/"><b>Documentation</b></a> &nbsp;|&nbsp;
    <a href="docs/run-guide.md"><b>Quickstart &amp; Run Guide</b></a> &nbsp;|&nbsp;
    <a href="ROADMAP.md"><b>Roadmap</b></a> &nbsp;|&nbsp;
    <a href="CONTRIBUTING.md"><b>Contributing</b></a> &nbsp;|&nbsp;
    <a href="LICENSE"><b>MIT License</b></a>
  </p>
</div>

---

## Why Tonoplast

**Tonoplast** is an open-core reconciliation engine that turns messy supplier, inventory, and dispatch spreadsheets into verified stock truth, prevented shortages, and recovered cash—without an ERP overhaul.

Mid-size and enterprise manufacturers rely on sub-tier suppliers whose advance shipping notices (ASNs) frequently arrive via spreadsheets or portals with mismatched units (`BOX_100`, `BAG_250`, `MT`), supplier SKU aliases, and mixed date formats. Rigid ERP gate rules quarantine those dispatches instead of linking them to open purchase orders—causing false production-halt alarms while hiding genuine component shortages and damaged/quarantined warehouse stock.

**Tonoplast** harmonizes inbound supplier dispatches in-database using embedded **DuckDB** columnar SQL and Python UDFs, reconciles physical warehouse counts into **True Available-to-Promise (ATP)** stock, runs multi-level **Bill-of-Materials (BOM)** explosions, exports a 5-sheet `.xlsx` Reconciliation Pack, and pinpoints exact production lines and revenue at risk.

---

## Live Preview: Operational Cockpit & Audit Export

### 1. Inbound Triage Cockpit (`http://localhost:8501`)
Real-time **Tonoplast Guard** mode neutralizing supplier SKU/UOM quarantine false alarms while ranking true net BOM starvation exposure and phantom inventory across active production lines:

![Tonoplast Operational Cockpit Tab 1 Inbound Triage](assets/screenshots/cockpit-triage.png)

### 2. Exported 5-Sheet Excel Reconciliation Pack (`tonoplast_reconciliation_pack.xlsx`)
One-click workbook export (`GET /api/v1/export/reconciliation`) containing `Executive_Summary`, `ASN_Reconciliation`, `True_ATP_&_Phantom_Stock`, `BOM_Starvation_Risks`, and `SHA256_Audit_Ledger`:

![Tonoplast Exported 5-Sheet Excel Reconciliation Pack](assets/screenshots/reconciliation-workbook.png)

---

## Quickstart (Docker or Local Python)

### Option A: Local Docker Deployment (Cockpit UI + REST API)

```bash
docker compose up -d

# Or pull a released image from GitHub Container Registry:
# docker pull ghcr.io/khprateek/tonoplast:latest
```

Set `TONOPLAST_DEMO_MODE=false` to boot with clean empty tables and downloadable CSV/Excel starter templates instead of sample demo data.

- **Shortage-Risk Cockpit UI**: `http://localhost:8501`
- **REST API & Swagger Docs**: `http://localhost:8000/docs`

### Option B: Local Python Environment

```bash
python -m venv .venv
source .venv/Scripts/activate   # PowerShell: .\.venv\Scripts\Activate.ps1
pip install -e ".[dev]"

# Launch Cockpit UI + REST API together (shared DuckDB instance)
python scripts/entrypoint.py

# Or launch separately (set TONOPLAST_DB_PATH=:memory: if running both terminals concurrently)
python -m streamlit run src/tonoplast/app/app.py
python -m uvicorn tonoplast.api.server:app --reload
```

---

## Core Architecture

```
  CSV / Excel Feeds ──► Column Auto-Mapper ──► DuckDB Embedded Columnar SQL
  (ASNs, POs, WMS,       & Schema Validator     ├─ Python UDFs (UOM, Fuzzy SKU, Dates)
   BOMs, Schedules)                             ├─ True ATP Inventory View
                                                ├─ Recursive N-Level BOM Explosion
                                                └─ Triage Queue & Financial ROI
                                                       │
                             ┌─────────────────────────┴─────────────────────────┐
                             ▼                                                   ▼
                   Cockpit UI (:8501)                                  FastAPI REST API (:8000/docs)
```

### Key Capabilities

- **CSV & Excel Supplier Ingestion**: Upload `.csv` or `.xlsx` files via UI (`Tab 6: Data Import & SQL`) or `POST /api/v1/ingest/{table_name}` with automatic header alias mapping and schema validation.
- **SKU & UOM Normalization**: Converts bulk packaging (`BOX_100`, `PK_50`, `CRATE_40`), hardware counts (`DZN`, `GROSS`, `PAIR`), and weight-to-piece units (`MT` ↔ `KG` ↔ `EA`), while reconciling SKU aliases using exact, hyphen-stripped, catalog cross-reference, and Jaro-Winkler ($\ge 0.85$) matching with revision and digit-transposition guards.
- **Multi-Format Date Parsing**: Disambiguates `DD/MM/YYYY`, `MM/DD/YYYY`, ISO timestamps, compact EDI `YYYYMMDD`, 5-digit Excel serials, and Unix epochs.
- **True ATP & Phantom Stock Detection**: Reconciles ERP book quantities against physical warehouse cycle counts and quality holds (`ATP = max(0, Q_wms - Q_allocated - Q_hold)`).
- **Recursive Multi-Level BOM Shortage Engine**: Traces component shortages across arbitrary BOM depths (`WITH RECURSIVE`) into assembly-line starvation hours and downtime economics.
- **1-Click Overrides & SHA-256 Audit Ledger**: Commits planner approvals and rollbacks to DuckDB with a tamper-evident cryptographic hash chain.
- **What-If Disruption Simulator**: Models compound transit delays, supplier defect spikes, and demand surges with an additive risk-attribution waterfall.

---

## Open Core Edition Matrix

Tonoplast follows an Open Core model pairing this MIT-licensed Community codebase with optional commercial Enterprise plugins and managed Cloud hosting:

| Capability | Tonoplast Community (Free · Open Source) | Tonoplast Enterprise (Paid) | Tonoplast Cloud (Optional Managed SaaS) |
| :--- | :---: | :---: | :---: |
| CSV / Excel supplier data ingestion | Included | Included | Included |
| SKU and UOM normalization | Included | Included | Included |
| PO and shipment reconciliation | Included | Included | Included |
| Inventory (True ATP) and recursive BOM calculations | Included | Included | Included |
| Shortage-risk cockpit dashboard | Included | Included | Included |
| Local Docker deployment & REST API + Swagger docs | Included | Included | Included |
| SAP / Oracle / other ERP connectors | — | Included | Included |
| EDI integration (X12 / EDIFACT) | — | Included | Included |
| Multi-plant & multi-tenant management | — | Included | Included |
| Role-based permissions (RBAC) & SSO (SAML / OIDC) | — | Included | Included |
| Multi-step approval workflows & compliance audit exports | — | Included | Included |
| Advanced alerting & escalation (Slack, Teams, PagerDuty) | — | Included | Included |
| Managed upgrades & commercial support | — | Included | Included |
| Managed hosting, automated backups & centralized monitoring | — | — | Included |

Extension interfaces for custom connectors, auth providers, and notification sinks live in [`src/tonoplast/engine/plugins.py`](src/tonoplast/engine/plugins.py). See [ROADMAP.md](ROADMAP.md) for upcoming Core Engine, Multi-Pack, Enterprise, and Cloud milestones.

---

## Automated Tests

```bash
python -m pytest -v
```

Covers UOM/SKU/date harmonization, DuckDB analytical SQL views, recursive multi-level BOM explosions, SHA-256 audit chain integrity, CSV/Excel ingestion, FastAPI REST endpoints, plugin hooks, scale benchmarks, and Streamlit cockpit rendering.

---

## Documentation & Problem Guides

- [Full Docs Site](https://khprateek.github.io/tonoplast/) &nbsp;|&nbsp; [AI Index (`llms.txt`)](docs/llms.txt)
- [Fix Supplier SKU & UOM Drift](docs/guides/sku-uom-harmonization.md)
- [Catch Phantom Inventory with True ATP](docs/guides/true-atp-phantom-stock.md)
- [Multi-Level BOM Starvation in SQL](docs/guides/bom-starvation-sql.md)
- [Reconcile SAP, Tally & Zoho Spreadsheets](docs/guides/spreadsheet-erp-reconciliation.md)
- [FAQ & Comparison](docs/faq-and-comparison.md)

---

## License

Licensed under the [MIT License](LICENSE).
