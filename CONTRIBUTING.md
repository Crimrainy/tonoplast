# Contributing to Tonoplast

Thank you for contributing to **Tonoplast**!

## Development Setup

```bash
python -m venv .venv
source .venv/Scripts/activate   # Windows Git Bash (or .\.venv\Scripts\Activate.ps1 in PowerShell)
pip install -e ".[dev]"
pytest -v
```

## Running Locally

- **Unified API + UI (Recommended)**: `python scripts/entrypoint.py` (starts `:8000` API + `:8501` UI sharing one DuckDB instance)
- **Clean Empty Startup (Default)**: `TONOPLAST_DEMO_MODE=false` boots empty schema tables; load sample plant data anytime inside Tab 1 or via `TONOPLAST_DEMO_MODE=true`
- **Standalone UI / API**: `python -m streamlit run src/tonoplast/app/app.py` or `python -m uvicorn tonoplast.api.server:app --reload`
- **Sample Demo Dataset**: `python -m tonoplast.data_generator.generate_all --extra-asns 480`

## High-Impact First Contributions

Looking for a `good first issue`? Great places to start:
- Adding real-world ERP/Q-Commerce CSV/XLSX column aliases in [`src/tonoplast/ingestion/loader.py`](src/tonoplast/ingestion/loader.py) (`TABLE_SCHEMAS`) with round-trip tests in `tests/test_ingestion_and_api.py`.
- Expanding UOM conversion synonyms and regional date formats in [`src/tonoplast/engine/harmonizer.py`](src/tonoplast/engine/harmonizer.py).
- Reporting anonymized export edge cases using the **ERP / Marketplace CSV Adapter** issue form.

## Architecture Overview

- `src/tonoplast/engine/`: DuckDB DDL (`schema.sql`), analytical views (`views.sql`), SKU/UOM/date harmonizer (`harmonizer.py`), `TonoplastClient` (`client.py`), and Open Core plugin hooks (`plugins.py`).
- `src/tonoplast/ingestion/`: CSV & Excel parser, column alias mapper, and schema validator.
- `src/tonoplast/api/`: FastAPI REST endpoints and OpenAPI specification.
- `src/tonoplast/app/`: Streamlit planner cockpit UI.

## Pull Request Guidelines

1. Keep PRs focused and include tests under `tests/`.
2. Ensure the full `pytest -v` suite passes before submitting.
3. Follow Conventional Commits (`feat:`, `fix:`, `docs:`, `test:`, `refactor:`).
4. By submitting a pull request, you agree that your contributions are licensed under the repository's [MIT License](LICENSE).
