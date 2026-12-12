"""
domain_config.py
Single Source of Truth (SSOT) for Tonoplast domain policies, tariffs,
workspace settings, and benchmark tiers.
"""

from __future__ import annotations

import os
from dataclasses import dataclass


def parse_bool_env(raw: str | None, default: bool = True) -> bool:
    """Parse boolean environment flags consistently across CLI, API, and UI."""
    if raw is None or not str(raw).strip():
        return default
    normalized = str(raw).strip().lower()
    if normalized in {"0", "false", "no", "n", "off"}:
        return False
    if normalized in {"1", "true", "yes", "y", "on"}:
        return True
    return default


DEFAULT_CURRENCY_SYMBOLS: dict[str, str] = {
    "INR": "Rs",
    "USD": "$",
    "EUR": "€",
    "GBP": "£",
    "JPY": "¥",
    "AED": "AED",
    "SGD": "S$",
}


def resolve_currency_symbol(currency_code: str, raw_symbol: str | None = None) -> str:
    """Resolve display currency symbol, respecting explicit env override first."""
    if raw_symbol is not None and str(raw_symbol).strip():
        return str(raw_symbol).strip()
    code = str(currency_code or "INR").strip().upper()
    return DEFAULT_CURRENCY_SYMBOLS.get(code, code)


def _parse_float_env(raw: str | None, default: float) -> float:
    if raw is None or not str(raw).strip():
        return default
    try:
        return float(str(raw).strip())
    except ValueError:
        return default


@dataclass(frozen=True)
class WorkspaceConfig:
    """Tenant/plant runtime configuration loaded from environment variables."""

    facility_name: str = os.getenv("TONOPLAST_FACILITY_NAME", "Default Plant Workspace")
    planner_role: str = os.getenv("TONOPLAST_PLANNER_ROLE", "Inbound & Materials Operations")
    currency_code: str = os.getenv("TONOPLAST_CURRENCY_CODE", "INR").strip().upper()
    currency_symbol: str = resolve_currency_symbol(
        os.getenv("TONOPLAST_CURRENCY_CODE", "INR"),
        os.getenv("TONOPLAST_CURRENCY_SYMBOL"),
    )
    timezone: str = os.getenv("TONOPLAST_TIMEZONE", "UTC")
    number_format: str = os.getenv("TONOPLAST_NUMBER_FORMAT", "auto").strip().lower()
    db_path: str = os.getenv("TONOPLAST_DB_PATH", ":memory:")
    schema_name: str = os.getenv("TONOPLAST_SCHEMA", "tonoplast")
    demo_mode: bool = parse_bool_env(os.getenv("TONOPLAST_DEMO_MODE"), default=True)
    planning_horizon_hours: float = _parse_float_env(os.getenv("TONOPLAST_PLANNING_HORIZON_HOURS"), 48.0)
    ebitda_margin_ratio: float = _parse_float_env(os.getenv("TONOPLAST_CONTRIBUTION_MARGIN_RATIO"), 0.15)
    freight_base: float = _parse_float_env(os.getenv("TONOPLAST_FREIGHT_BASE"), 0.0)
    freight_max: float = _parse_float_env(os.getenv("TONOPLAST_FREIGHT_MAX"), 0.0)
    freight_weight_tariff: float = _parse_float_env(os.getenv("TONOPLAST_FREIGHT_PER_KG"), 0.0)

    @classmethod
    def from_env(cls) -> "WorkspaceConfig":
        """Build a fresh WorkspaceConfig snapshot from current process env vars."""
        code = os.getenv("TONOPLAST_CURRENCY_CODE", "INR").strip().upper() or "INR"
        return cls(
            facility_name=os.getenv("TONOPLAST_FACILITY_NAME", "Default Plant Workspace"),
            planner_role=os.getenv("TONOPLAST_PLANNER_ROLE", "Inbound & Materials Operations"),
            currency_code=code,
            currency_symbol=resolve_currency_symbol(code, os.getenv("TONOPLAST_CURRENCY_SYMBOL")),
            timezone=os.getenv("TONOPLAST_TIMEZONE", "UTC"),
            number_format=os.getenv("TONOPLAST_NUMBER_FORMAT", "auto").strip().lower() or "auto",
            db_path=os.getenv("TONOPLAST_DB_PATH", ":memory:"),
            schema_name=os.getenv("TONOPLAST_SCHEMA", "tonoplast"),
            demo_mode=parse_bool_env(os.getenv("TONOPLAST_DEMO_MODE"), default=True),
            planning_horizon_hours=_parse_float_env(os.getenv("TONOPLAST_PLANNING_HORIZON_HOURS"), 48.0),
            ebitda_margin_ratio=_parse_float_env(os.getenv("TONOPLAST_CONTRIBUTION_MARGIN_RATIO"), 0.15),
            freight_base=_parse_float_env(os.getenv("TONOPLAST_FREIGHT_BASE"), 0.0),
            freight_max=_parse_float_env(os.getenv("TONOPLAST_FREIGHT_MAX"), 0.0),
            freight_weight_tariff=_parse_float_env(os.getenv("TONOPLAST_FREIGHT_PER_KG"), 0.0),
        )


DEFAULT_WORKSPACE = WorkspaceConfig.from_env()


# ==============================================================================
# 1. PLANNING HORIZON & TIME WINDOWS
# ==============================================================================
PLANNING_HORIZON_HOURS: float = 48.0
"""Standard production cycle buffer horizon in hours."""

# ==============================================================================
# 2. MARGIN & OPTIONAL EXPEDITE POLICIES (NEUTRAL BY DEFAULT)
# ==============================================================================
EBITDA_MARGIN_RATIO: float = 0.15
"""Default contribution margin ratio on finished assemblies (override via TONOPLAST_CONTRIBUTION_MARGIN_RATIO)."""

# ==============================================================================
# 3. OPTIONAL EXPEDITED FREIGHT TARIFF BRACKETS (UNCONFIGURED = 0.0)
# ==============================================================================
FREIGHT_BASE: float = 0.0
"""Minimum base dispatch fee for optional expedite estimates (configure via TONOPLAST_FREIGHT_BASE)."""

FREIGHT_MAX: float = 0.0
"""Optional ceiling cap per expedited dispatch (configure via TONOPLAST_FREIGHT_MAX)."""

FREIGHT_WEIGHT_TARIFF_PER_KG: float = 0.0
"""Optional weight tariff per kg for expedite estimates (configure via TONOPLAST_FREIGHT_PER_KG)."""

# ==============================================================================
# 4. HARMONIZATION & CONFIDENCE THRESHOLDS
# ==============================================================================
FUZZY_CONFIDENCE_THRESHOLD: float = 0.85
"""
Jaro-Winkler string similarity threshold for auto-clearing vendor SKU drift.
Matches below 0.85 are quarantined for manual planner review.
"""

EXACT_MATCH_CONFIDENCE: float = 1.00
HYPHEN_NORMALIZED_CONFIDENCE: float = 0.98
CATALOG_CROSS_REF_CONFIDENCE: float = 0.95
PO_TOKEN_SIMILARITY_CONFIDENCE: float = 0.89

# ==============================================================================
# 5. DATA LOCALITY & SCALE TIERS
# ==============================================================================
ENTERPRISE_SCALE_TIERS = {
    "Daily Plant Inbound (10k Rows)": {
        "asn_rows": 10000,
        "erp_ledger_rows": 500000,
        "network_egress_mb": 125.0,
        "external_etl_network_sec_1gbps": 1.0,
        "in_process_egress_mb": 0.0,
        "in_process_egress_sec": 0.0,
    },
    "Regional Multi-Plant Cluster (100k Rows)": {
        "asn_rows": 100000,
        "erp_ledger_rows": 2500000,
        "network_egress_mb": 625.0,
        "external_etl_network_sec_1gbps": 5.0,
        "in_process_egress_mb": 0.0,
        "in_process_egress_sec": 0.0,
    },
    "OEM National Supply Chain (1M Rows)": {
        "asn_rows": 1000000,
        "erp_ledger_rows": 10000000,
        "network_egress_mb": 2500.0,
        "external_etl_network_sec_1gbps": 20.0,
        "in_process_egress_mb": 0.0,
        "in_process_egress_sec": 0.0,
    },
}
