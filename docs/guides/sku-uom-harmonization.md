# Fixing Supplier SKU Drift & UOM Mismatches in Python and DuckDB

Sub-tier supplier dispatch sheets (`ASN_LINES_RAW`) frequently break rigid ERP imports for predictable data reasons: a vendor ships `10 BOX_100` instead of `1,000 EA`, strips hyphens (`6204ZZ` vs. `ENG-BRG-6204-01`), or sends `12/10/2026` alongside Unix epochs and Excel date serials.

**Tonoplast** solves this deterministically in [`src/tonoplast/engine/harmonizer.py`](https://github.com/tonoplast-labs/tonoplast/blob/main/src/tonoplast/engine/harmonizer.py) and registers the functions directly inside **DuckDB** (`udf_resolve_supplier_sku`, `udf_normalize_uom`, `udf_parse_asn_date`) so normalization runs in-process without external ETL hops.

---

## 1. Unit-of-Measure (UOM) Normalization (`normalize_uom_quantity`)

| Pattern / Unit | Target Base UOM | Rule Applied |
| :--- | :--- | :--- |
| `BOX_100`, `PK_50`, `CRATE_40`, `BAG_250`, `PALLET_20` | `EA` (or `PCS` / `NOS`) | Extracts multiplier matching `(BOX\|BAG\|CRATE\|PACK\|PK\|PALLET)[_\s\-/](\d+)` |
| `DZN` / `GROSS` / `PAIR` / `THOUSAND` | `EA` | Multiplies by `12`, `144`, `2`, or `1000` |
| `MT` / `TON` / `TONNE` | `KG` or `EA` | `* 1000` to `KG`, or `(qty * 1000) / unit_weight_kg` to `EA` |
| `LB` / `LBS` / `POUND` | `KG` | `* 0.45359237` |
| `G` / `GM` <-> `KG`, `ML` <-> `LTR`, `MM` <-> `MTR` | Metric SI target | `1000x` scale conversion |

---

## 2. Guarded SKU Resolution (`resolve_supplier_sku`)

Tonoplast cascades across high-precision lookup paths before running string similarity:

1. **Vendor Catalog Cross-Reference**: Reads `SUPPLIER_CATALOG_CROSS_REF` (normalized alphanumeric lookup).
2. **Exact & Hyphen-Normalized Match**: Compares against the referenced purchase order line (`po_part_num`).
3. **N-Gram Prefiltered Jaro-Winkler (`>= 0.85`)**: Scores candidates using boundary-padded adaptive character n-grams while blocking numeric transpositions (`detect_numeric_transposition`) so `6204` never silently maps to `6402`.

---

## 3. Multi-Format Date Parsing (`parse_asn_date`)

Supported inbound dispatch timestamp/date formats:
- **ISO & EDI**: `2026-10-12`, `20261012`
- **Regional Slash/Hyphen/Dot**: `12/10/2026`, `12.10.2026`, `10-12-26` (disambiguated via each vendor's `default_date_format` in `SUPPLIER_MASTER`, defaulting to `DD/MM/YYYY`)
- **Excel Serial Numbers**: 5-digit numbers (`35000–65000`) offset from `1899-12-30`
- **Unix Epoch Seconds**: 9–10 digit integer timestamps (`2000–2050`)
- **Named Months**: e.g., `12-Oct-2026`

---

## Verify One Line via REST API

```bash
curl -X POST http://localhost:8000/api/v1/harmonize/check \
  -H "Content-Type: application/json" \
  -d '{
    "raw_sku": "6204ZZ",
    "po_part_num": "ENG-BRG-6204-01",
    "raw_qty": 22,
    "raw_uom": "BOX_100",
    "target_uom": "EA",
    "raw_eta_date": "12/10/2026",
    "supplier_date_fmt": "DD/MM/YYYY"
  }'
```
