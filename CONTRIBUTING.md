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

- **Cockpit UI**: `python -m streamlit run src/tonoplast/app/app.py`
- **REST API + Swagger Docs**: `python -m uvicorn tonoplast.api.server:app --reload` (visit `http://localhost:8000/docs`)
- **Sample Demo Dataset**: `python -m tonoplast.data_generator.generate_all --extra-asns 480`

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
