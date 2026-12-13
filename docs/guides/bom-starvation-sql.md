# Multi-Level BOM Starvation Risk in Pure DuckDB SQL

When one sub-assembly component falls short at the warehouse gate, spreadsheet VLOOKUPs rarely show which top-level production line halts first or how much idle factory overhead is at stake.

**Tonoplast** computes multi-level Bill-of-Materials (BOM) explosions directly in embedded **DuckDB** using `WITH RECURSIVE` SQL—with no external ETL warehouse or batch ERP run required.

---

## Recursive BOM Explosion Architecture (`vw_bom_line_starvation_risk`)

Inside [`src/tonoplast/engine/views.sql`](https://github.com/tonoplast-labs/tonoplast/blob/main/src/tonoplast/engine/views.sql), `vw_bom_line_starvation_risk`:

1. **Explodes arbitrary BOM depths (`bom_tree`)**: Starts at `bom_level = 1` and traverses child sub-assemblies up to 10 levels deep (`bt.bom_depth < 10`) with cycle protection (`INSTR(...) = 0`) and compounding `scrap_allowance_pct`.
2. **Joins physical supply + harmonized in-transit ASNs**: Sums pickable stock from `vw_inventory_true_atp` plus open PO deliveries reconciled through `vw_asn_harmonized_lineage`.
3. **Calculates time-to-starvation & financial exposure**:
   - Compares `hours_to_starvation_legacy` (when malformed ASNs are dropped) against `hours_to_starvation_harmonized` (in-DB reconciled qty + planner overrides).
   - Evaluates unproduced output value + `plant_idle_cost` across the configured `TONOPLAST_PLANNING_HORIZON_HOURS` (`48.0h` default), with optional expedite freight tariff parameters (`TONOPLAST_FREIGHT_BASE`, `TONOPLAST_FREIGHT_PER_KG`) defaulting to `0.0` unless configured.

---

## Session-Isolated What-If Stress Testing

Tonoplast evaluates compound supply disruptions live in columnar RAM via `SIMULATION_PARAMETERS` (isolated per `session_id`):

```bash
curl -X POST http://localhost:8000/api/v1/simulate \
  -H "Content-Type: application/json" \
  -d '{
    "transit_delay_days": 3,
    "quarantine_defect_pct": 0.20,
    "demand_surge_multiplier": 1.25
  }'
```

This returns an additive risk-attribution waterfall separating:
1. Baseline true shortage
2. Logistics transit drift
3. Quarantine defect spike
4. Throughput demand surge

---

## Local SHA-256 Override Trail

When a planner approves or reverts a reconciliation override in **Tab 1** (`POST /api/v1/overrides`), Tonoplast records each action in `AUDIT_LOG_LEDGER` linked by `prev_hash` -> `sha256_hash`. Verify chain integrity anytime via **Tab 5 (`5. Audit & SQL`)**, `GET /api/v1/audit`, or inspect the `SHA256_Audit_Ledger` sheet in `GET /api/v1/export/reconciliation`.
