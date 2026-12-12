"""
Tonoplast Community REST API (FastAPI + OpenAPI/Swagger).

Provides HTTP/JSON endpoints for inbound ASN harmonization, CSV/Excel ingestion,
True ATP inventory reconciliation, multi-level BOM starvation risk, what-if
simulations, planner override commits/rollbacks, and audit verification.
"""

from __future__ import annotations

import os
from typing import Any, Dict, List, Optional
from fastapi import FastAPI, File, HTTPException, Query, UploadFile
from pydantic import BaseModel, Field

from tonoplast.engine import TonoplastClient
from tonoplast.engine.harmonizer import (
    normalize_uom_quantity,
    parse_asn_date,
    resolve_supplier_sku,
)
from tonoplast.ingestion import load_tabular_file, validate_and_prepare_table


class SimulationRequest(BaseModel):
    transit_delay_days: int = Field(0, ge=0, le=30)
    quarantine_defect_pct: float = Field(0.0, ge=0.0, le=1.0)
    demand_surge_multiplier: float = Field(1.0, ge=0.5, le=5.0)


class OverrideRequest(BaseModel):
    asn_line_id: str
    resolved_part_num: str
    normalized_qty: float = Field(..., ge=0.0)
    normalized_uom: str = "EA"
    normalized_eta_date: str
    action: str = "PLANNER_APPROVED_EXPEDITE"
    user: str = "api_operator"


class HarmonizeCheckRequest(BaseModel):
    raw_sku: str
    po_part_num: Optional[str] = None
    raw_qty: float = 1.0
    raw_uom: str = "EA"
    target_uom: str = "EA"
    pack_size_ea: float = 1.0
    unit_weight_kg: float = 1.0
    raw_eta_date: str = ""
    supplier_date_fmt: str = "YYYY-MM-DD"


def _df_records(df: Any) -> List[Dict[str, Any]]:
    if df is None or len(df) == 0:
        return []
    clean = df.copy()
    for col in clean.columns:
        if "datetime" in str(clean[col].dtype) or "date" in col:
            clean[col] = clean[col].astype(str)
    return clean.where(clean.notna(), None).to_dict(orient="records")


def create_app(data_dir: str | None = None, db_path: str | None = None) -> FastAPI:
    api = FastAPI(
        title="Tonoplast Supply Chain API",
        description=(
            "Open-source inbound supplier reconciliation, SKU/UOM harmonization, "
            "True ATP inventory, and BOM shortage-risk API."
        ),
        version="0.1.0",
        docs_url="/docs",
        redoc_url="/redoc",
    )

    resolved_dir = data_dir or os.getenv("DATA_OUTPUT_DIR", "data/raw")
    resolved_db = db_path if db_path is not None else os.getenv("TONOPLAST_DB_PATH", ":memory:")
    client = TonoplastClient(data_dir=resolved_dir, db_path=resolved_db)
    api.state.client = client

    @api.get("/health", tags=["System"])
    def health() -> Dict[str, Any]:
        client._ensure_ready()
        return {
            "status": "ok",
            "engine_mode": client.mode,
            "schema": client.schema,
            "session_id": client.session_id,
        }

    @api.get("/api/v1/summary", tags=["Analytics"])
    def get_summary() -> Dict[str, Any]:
        marts = client.compute_analytical_marts()
        return {
            "engine_mode": marts["engine_mode"],
            "compute_source": marts["compute_source"],
            "query_latency_ms": marts["query_latency_ms"],
            "financial_roi": marts["financial_roi_mart"],
            "telemetry": marts["telemetry"],
        }

    @api.get("/api/v1/triage", tags=["Triage"])
    def get_triage_queue(
        verdict: Optional[str] = Query(None, description="Filter by operational_verdict"),
        limit: int = Query(100, ge=1, le=5000),
    ) -> Dict[str, Any]:
        marts = client.compute_analytical_marts()
        df = marts["triage_queue"]
        if verdict:
            df = df[df["operational_verdict"] == verdict]
        return {
            "count": len(df),
            "items": _df_records(df.head(limit)),
        }

    @api.get("/api/v1/inventory", tags=["Inventory"])
    def get_inventory_atp() -> Dict[str, Any]:
        marts = client.compute_analytical_marts()
        df = marts["inventory_mart"]
        return {
            "count": len(df),
            "items": _df_records(df),
        }

    @api.get("/api/v1/starvation", tags=["BOM Risk"])
    def get_starvation_risk(shortages_only: bool = False) -> Dict[str, Any]:
        marts = client.compute_analytical_marts()
        df = marts["bom_risk_mart"]
        if shortages_only:
            df = df[df["true_net_deficit_qty"] > 0]
        return {
            "count": len(df),
            "items": _df_records(df),
        }

    @api.post("/api/v1/simulate", tags=["Simulation"])
    def run_simulation(req: SimulationRequest) -> Dict[str, Any]:
        sim = client.compute_simulation_marts(
            transit_delay_days=req.transit_delay_days,
            quarantine_defect_pct=req.quarantine_defect_pct,
            demand_surge_multiplier=req.demand_surge_multiplier,
        )
        return {
            "simulation_parameters": sim["simulation_parameters"],
            "delta_net_risk_inr": sim["delta_net_risk_inr"],
            "delta_total_exposure_inr": sim["delta_total_exposure_inr"],
            "delta_min_hours_to_halt": sim["delta_min_hours_to_halt"],
            "waterfall": sim["waterfall_data"],
            "financial_roi": sim["simulated"]["financial_roi_mart"],
        }

    @api.post("/api/v1/overrides", tags=["Triage"])
    def approve_override(req: OverrideRequest) -> Dict[str, Any]:
        latency_ms = client.approve_harmonization_override(
            asn_line_id=req.asn_line_id,
            resolved_part_num=req.resolved_part_num,
            normalized_qty=req.normalized_qty,
            normalized_uom=req.normalized_uom,
            normalized_eta_date=req.normalized_eta_date,
            action=req.action,
            user=req.user,
        )
        return {"status": "committed", "latency_ms": latency_ms, "asn_line_id": req.asn_line_id}

    @api.delete("/api/v1/overrides/{asn_line_id}", tags=["Triage"])
    def revert_override(asn_line_id: str, user: str = "api_operator") -> Dict[str, Any]:
        latency_ms = client.revert_planner_override(asn_line_id=asn_line_id, user=user)
        return {"status": "reverted", "latency_ms": latency_ms, "asn_line_id": asn_line_id}

    @api.post("/api/v1/overrides/reset", tags=["Triage"])
    def reset_overrides() -> Dict[str, Any]:
        latency_ms = client.reset_planner_overrides()
        return {"status": "reset", "latency_ms": latency_ms}

    @api.get("/api/v1/audit", tags=["Audit"])
    def get_audit_ledger() -> Dict[str, Any]:
        df, chain_valid = client.get_verified_audit_ledger()
        return {
            "chain_valid": chain_valid,
            "count": len(df),
            "entries": _df_records(df),
        }

    @api.post("/api/v1/harmonize/check", tags=["Harmonizer"])
    def check_harmonization(req: HarmonizeCheckRequest) -> Dict[str, Any]:
        part, method, conf = resolve_supplier_sku(
            req.raw_sku,
            req.po_part_num,
            catalog_map=client._build_catalog_map() or None,
        )
        norm_qty = normalize_uom_quantity(
            req.raw_qty,
            req.raw_uom,
            req.target_uom,
            pack_size_ea=req.pack_size_ea,
            unit_weight_kg=req.unit_weight_kg,
        )
        parsed_dt = parse_asn_date(req.raw_eta_date, req.supplier_date_fmt) if req.raw_eta_date else None
        return {
            "resolved_part_num": part,
            "sku_match_method": method,
            "sku_confidence": conf,
            "normalized_qty": norm_qty,
            "target_uom": req.target_uom,
            "parsed_eta_date": str(parsed_dt) if parsed_dt else None,
        }

    @api.post("/api/v1/ingest/{table_name}", tags=["Ingestion"])
    async def ingest_file(table_name: str, file: UploadFile = File(...)) -> Dict[str, Any]:
        content = await file.read()
        try:
            raw_df = load_tabular_file(content, filename=file.filename)
            report = validate_and_prepare_table(raw_df, target_table=table_name)
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        except Exception as exc:
            raise HTTPException(status_code=422, detail=f"Failed parsing uploaded file: {exc}") from exc

        if not report.is_valid:
            raise HTTPException(
                status_code=422,
                detail={
                    "message": "Missing required columns for target table.",
                    "missing_required": report.missing_required,
                    "mapped_columns": report.mapped_columns,
                },
            )

        rows = client.ingest_table(report.table_name, report.dataframe)
        return {
            "status": "ingested",
            "table_name": report.table_name,
            "rows_loaded": rows,
            "mapped_columns": report.mapped_columns,
            "warnings": report.warnings,
        }

    return api


app = create_app()
