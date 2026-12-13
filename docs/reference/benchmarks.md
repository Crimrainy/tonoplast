# Benchmarks & Scalability

Tonoplast includes a reproducible benchmark suite in [`src/tonoplast/benchmarks/scale_benchmark.py`](https://github.com/tonoplast-labs/tonoplast/blob/main/src/tonoplast/benchmarks/scale_benchmark.py) that measures two distinct workloads:

1. **End-to-End Mixed Pipeline (`500`–`10,000` ASN rows):** Compares Tonoplast's full DuckDB SQL view graph + Python harmonization UDF calls against an in-memory row-by-row Python dictionary loop.
2. **Pure Columnar SQL Aggregation (`10,000`–`1,000,000` rows):** Measures in-process DuckDB `GENERATE_SERIES` columnar aggregation throughput vs. serialized external ETL network egress.

---

## Running the Benchmark

```bash
# Default scales (500 to 10,000 ASN rows)
python -m tonoplast.benchmarks.scale_benchmark

# Include 10k / 100k / 1M columnar aggregation benchmark
python -m tonoplast.benchmarks.scale_benchmark --million-rows
```

---

## Reference Measurements (Python 3.12 · DuckDB Embedded · Local Workstation)

Observed locally via `python -m tonoplast.benchmarks.scale_benchmark --million-rows`:

### 1. End-to-End Mixed SQL + Python UDF Pipeline (`500`–`10,000` ASN rows)

| Batch Rows | DuckDB + UDF Latency (ms) | In-Memory Python Dict Loop (ms) | DuckDB Throughput (rows/sec) |
| :---: | :---: | :---: | :---: |
| 500 | 446.43 | 17.65 | 1,120 |
| 2,500 | 746.99 | 53.68 | 3,347 |
| 5,000 | 1,255.19 | 105.56 | 3,983 |
| 10,000 | 2,347.88 | 233.96 | 4,259 |

*Why the difference on small in-memory batches?* On `500`–`10,000` rows, `compute_analytical_marts()` materializes all 5 analytical SQL views (including recursive BOM explosion, deduplication, and triage) and invokes Python UDFs row-wise for unresolved SKUs/UOMs/dates, whereas the baseline `benchmark_legacy_row_by_row` function runs a bare dictionary loop with zero SQL engine overhead or persistence. As batch size grows (`500` → `10,000`), DuckDB's amortized setup scales throughput from `1,120` to `4,259 rows/sec`.

### 2. Pure In-Process DuckDB Columnar Aggregation (`10k`–`1M` rows)

| Scale Tier Rows | Columnar Latency (ms) | Throughput (rows/sec) | In-Process Network Egress | External ETL Egress (MB) |
| :---: | :---: | :---: | :---: | :---: |
| 10,000 | 2.32 | 4,310,345 | 0.0 MB | 0.48 MB |
| 100,000 | 3.55 | 28,169,014 | 0.0 MB | 4.77 MB |
| 1,000,000 | 15.90 | 62,893,082 | 0.0 MB | 47.68 MB |

For pure relational SQL aggregations (where `sku_fast_path` resolves exact/hyphen/catalog matches in SQL without calling Python UDFs), DuckDB evaluates **1,000,000 rows in `15.90 ms` (`~62.9M rows/sec`)** with zero external network serialization overhead.
