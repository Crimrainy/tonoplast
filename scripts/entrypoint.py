#!/usr/bin/env python3
"""
Container Entrypoint for Tonoplast Community.

1. Bootstraps the DuckDB schema, analytical views, and initial data directory.
2. Starts the FastAPI REST & OpenAPI service on port 8000 in a shared-process thread.
3. Launches the Streamlit Materials Cockpit UI on port 8501 in the same OS process
   so both API and UI can safely access the local DuckDB file without cross-process lock errors.
"""

from __future__ import annotations

import os
import sys
import threading
import uvicorn
from streamlit.web import cli as stcli

from tonoplast.engine import get_shared_client


class _ThreadedUvicornServer(uvicorn.Server):
    """Uvicorn server variant safe to run inside a background thread."""

    def install_signal_handlers(self) -> None:
        return None


def main() -> None:
    data_dir = os.getenv("DATA_OUTPUT_DIR", "data/raw")
    db_path = os.getenv("TONOPLAST_DB_PATH", "data/tonoplast_db.duckdb")
    os.environ.setdefault("DATA_OUTPUT_DIR", data_dir)
    os.environ.setdefault("TONOPLAST_DB_PATH", db_path)
    api_port = int(os.getenv("TONOPLAST_API_PORT", "8000"))
    ui_port = os.getenv("STREAMLIT_SERVER_PORT", "8501")

    client = get_shared_client(data_dir=data_dir, db_path=db_path)
    mode, ms = client.bootstrap_schema_and_data()
    print(
        f"[Tonoplast Boot] Ready ({mode}, demo_mode={client.demo_mode}) "
        f"in {ms:.2f} ms. Schema: {client.sql_schema}"
    )

    print(f"[Tonoplast Boot] Starting REST API + Swagger docs on http://0.0.0.0:{api_port}/docs")
    api_config = uvicorn.Config(
        "tonoplast.api.server:app",
        host="0.0.0.0",
        port=api_port,
        log_level="info",
    )
    api_server = _ThreadedUvicornServer(api_config)
    api_thread = threading.Thread(target=api_server.run, name="tonoplast-api", daemon=True)
    api_thread.start()

    try:
        print(f"[Tonoplast Boot] Starting Cockpit UI on http://0.0.0.0:{ui_port}")
        sys.argv = [
            "streamlit",
            "run",
            "src/tonoplast/app/app.py",
            f"--server.port={ui_port}",
            "--server.address=0.0.0.0",
            "--server.headless=true",
        ]
        sys.exit(stcli.main())
    finally:
        api_server.should_exit = True
        api_thread.join(timeout=5.0)
        client.close()


if __name__ == "__main__":
    main()
