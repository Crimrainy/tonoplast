# Catching Phantom Inventory with True ATP in SQL

Book inventory inside an ERP frequently disagrees with what pickers can physically pull off warehouse shelves. Damaged stock sitting on QA hold, unposted consumption allocations, and cycle-count shrinkage create **phantom inventory**—causing assembly lines or fulfillment teams to think material is available until minutes before dispatch.

---

## Why Naive ERP ATP Breaks Operations

Standard ERP availability formulas treat book balances as 100% usable:

```text
Naive ERP ATP = ERP Book On-Hand
```

If `WAREHOUSE_INVENTORY_LEDGER` records `1,000` units on book, but physical cycle counts show `820` units (`180` missing/phantom), `120` allocated to production, and `60` quarantined in quality hold, true pickable inventory is only **`640` units**—not `1,000`.

---

## How Tonoplast Computes True ATP in DuckDB

In [`src/tonoplast/engine/views.sql`](https://github.com/Khprateek/tonoplast/blob/main/src/tonoplast/engine/views.sql), `vw_inventory_true_atp` joins `WAREHOUSE_INVENTORY_LEDGER` with `ITEM_MASTER` and computes:

- **True Pickable ATP**:
  ```sql
  GREATEST(0.0, w.wms_physical_counted_qty - w.allocated_to_prod_qty - w.quality_hold_qty)
  ```
- **Phantom Inventory Quantity**:
  ```sql
  GREATEST(0.0, w.erp_system_on_hand_qty - w.wms_physical_counted_qty)
  ```
- **Phantom Capital Distortion**: Multiplies phantom quantity by `i.standard_cost_inr` inside the active workspace currency.

---

## Step-by-Step Workflow on Your Spreadsheets

1. Download blank templates via **Tab 6 (`6. Data Import & SQL`)** or `GET /api/v1/templates/WAREHOUSE_INVENTORY_LEDGER`.
2. Export your ERP book balance (`erp_system_on_hand_qty`) alongside your physical WMS cycle counts (`wms_physical_counted_qty`), allocations (`allocated_to_prod_qty`), and QA hold counts (`quality_hold_qty`). Common headers like `SKU`, `Physical Qty`, `Book Qty`, and `Hold Qty` auto-map automatically.
3. Upload `ITEM_MASTER` and `WAREHOUSE_INVENTORY_LEDGER` via UI or API:
   ```bash
   curl -X POST http://localhost:8000/api/v1/ingest/WAREHOUSE_INVENTORY_LEDGER \
     -F "file=@cycle_counts.xlsx"
   ```
4. Inspect discrepancies via **Tab 2 (`2. Inventory & Starvation`)**, query `GET /api/v1/inventory`, or export the `True_ATP_&_Phantom_Stock` sheet inside `GET /api/v1/export/reconciliation`.

---

## Related Guides

- [Multi-Level BOM Starvation in DuckDB](bom-starvation-sql.md)
- [Reconciling SAP, Tally & Zoho Spreadsheets](spreadsheet-erp-reconciliation.md)
