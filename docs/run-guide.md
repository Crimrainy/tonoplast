# Tonoplast Run & Operations Guide (`docs/run-guide.md`)

Guide to running **Tonoplast Community** locally via Docker or Python, uploading your own CSV/Excel datasets, querying the REST API, and running the automated test suite.

---

## 1. Local Docker Deployment (UI + REST API)

Launch the containerized stack (persistent DuckDB database + FastAPI REST server + Streamlit Cockpit):

```bash
docker compose up -d
```

- **Cockpit UI**: `http://localhost:8501`
- **API & Swagger OpenAPI Docs**: `http://localhost:8000/docs`
- **Health Endpoint**: `http://localhost:8000/health`

Shut down with:

```bash
docker compose down
```

---

## 2. Local Python Development Setup

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -e ".[dev]"
Copy-Item .env.example .env
```

### Launch Services Locally

- **Streamlit Cockpit UI**:
  ```powershell
  .\.venv\Scripts\python.exe -m streamlit run src/tonoplast/app/app.py
  ```
- **FastAPI REST Server**:
  ```powershell
  .\.venv\Scripts\python.exe -m uvicorn tonoplast.api.server:app --host 0.0.0.0 --port 8000 --reload
  ```

---

## 3. Importing Real Supplier & Plant Data (CSV / Excel)

Upload `.csv` or `.xlsx` sheets using either **Tab 6 (`6. Data Import & SQL`)** in the Cockpit UI or the REST API:

```bash
curl -X POST http://localhost:8000/api/v1/ingest/ASN_LINES_RAW \
  -F "file=@path/to/supplier_dispatches.xlsx"
```

Supported tables (`TABLE_SCHEMAS` in [`src/tonoplast/ingestion/loader.py`](../src/tonoplast/ingestion/loader.py)):
- `ASN_LINES_RAW`
- `PURCHASE_ORDER_LINES`
- `WAREHOUSE_INVENTORY_LEDGER`
- `BILL_OF_MATERIALS`
- `ITEM_MASTER`
- `PRODUCTION_SCHEDULES`
- `SUPPLIER_MASTER`
- `SUPPLIER_CATALOG_CROSS_REF`

To regenerate the built-in synthetic sample dataset (`seed = 202610`):

```powershell
.\.venv\Scripts\python.exe -m tonoplast.data_generator.generate_all --extra-asns 480
```

---

## 4. Running Automated Tests & Benchmarks

```powershell
# Run full unit, ingestion, API, and cockpit test suites
.\.venv\Scripts\python.exe -m pytest -v

# Run DuckDB vs row-by-row Python ETL scale benchmark (500 to 10,000 rows + 1M aggregation)
.\.venv\Scripts\python.exe -m tonoplast.benchmarks.scale_benchmark --million-rows
```
