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


@dataclass(frozen=True)
class WorkspaceConfig:
    """Tenant/plant runtime configuration loaded from environment variables."""

    facility_name: str = os.getenv("TONOPLAST_FACILITY_NAME", "Demo Plant-1 • Assembly Operations")
    planner_role: str = os.getenv("TONOPLAST_PLANNER_ROLE", "Inbound Materials & Line-Feed Planner")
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

    @classmethod
    def from_env(cls) -> "WorkspaceConfig":
        """Build a fresh WorkspaceConfig snapshot from current process env vars."""
        code = os.getenv("TONOPLAST_CURRENCY_CODE", "INR").strip().upper() or "INR"
        return cls(
            facility_name=os.getenv("TONOPLAST_FACILITY_NAME", "Demo Plant-1 • Assembly Operations"),
            planner_role=os.getenv("TONOPLAST_PLANNER_ROLE", "Inbound Materials & Line-Feed Planner"),
            currency_code=code,
            currency_symbol=resolve_currency_symbol(code, os.getenv("TONOPLAST_CURRENCY_SYMBOL")),
            timezone=os.getenv("TONOPLAST_TIMEZONE", "UTC"),
            number_format=os.getenv("TONOPLAST_NUMBER_FORMAT", "auto").strip().lower() or "auto",
            db_path=os.getenv("TONOPLAST_DB_PATH", ":memory:"),
            schema_name=os.getenv("TONOPLAST_SCHEMA", "tonoplast"),
            demo_mode=parse_bool_env(os.getenv("TONOPLAST_DEMO_MODE"), default=True),
        )


DEFAULT_WORKSPACE = WorkspaceConfig.from_env()


# ==============================================================================
# 1. PLANNING HORIZON & TIME WINDOWS
# ==============================================================================
PLANNING_HORIZON_HOURS: float = 48.0
"""Standard production cycle buffer horizon in hours."""

# ==============================================================================
# 2. FINANCIAL ROI & MARGIN POLICIES
# ==============================================================================
EBITDA_MARGIN_RATIO: float = 0.15
"""Protected operating contribution margin ratio on finished assemblies."""

AVOIDED_PANIC_FREIGHT_INR: float = 135000.0
"""Estimated avoided panic freight cost across 3 uncoordinated emergency dispatches."""

HOT_SHOT_BENCHMARK_FREIGHT_INR: float = 45000.0
"""Dedicated single hot-shot air/road courier charter cost for emergency component rescue."""

# ==============================================================================
# 3. EXPEDITED FREIGHT TARIFF BRACKETS
# ==============================================================================
FREIGHT_BASE_INR: float = 25000.0
"""Minimum base dispatch fee for dedicated courier / hot-shot transit."""

FREIGHT_MAX_INR: float = 75000.0
"""Maximum ceiling cap on standard regional air/road emergency charter per component."""

FREIGHT_WEIGHT_TARIFF_INR_PER_KG: float = 4.5
"""Incremental weight tariff per kilogram for expedited component dispatch."""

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
