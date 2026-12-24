# 04 · ETL and transformation

```
WideWorldImporters-Full.bak (127 MB, SHA-256 checked)
  └─ RESTORE into local SQL Server 2025 Developer
       └─ etl/extract_wwi.py (pyodbc) ─► data/extract/*.parquet   14 tables, selected columns, MANIFEST.json
            └─ sql/00_sources_duckdb.sql            raw_* tables + calendar   (Snowflake: snowflake/sql/01_load.sql)
               sql/01_staging.sql                   typed, renamed, order type, stock move type
               sql/02_model.sql                     star schema, order roll-up (recursive), item ledger, month-end stock
               sql/03_analysis/a01–a09              one table per business question
               sql/04_validation.sql                22 checks
                 └─ data/processed/*.parquet ─► Power BI (30/30 DAX checks)
```

## Design choices
- **Extract → load → transform (ELT).** Extraction copies source columns unchanged; all business logic lives in SQL
  that runs in the warehouse, so the same files run on DuckDB and Snowflake.
- **One SQL source, two engines.** `snowflake/build_snowflake_sql.py` transpiles the DuckDB SQL with sqlglot. It
  handles real semantic differences (DuckDB's `GREATEST` ignores NULLs, Snowflake's doesn't → `GREATEST_IGNORE_NULLS`).
- **Backorder chains** (242 backorders were themselves backordered) are resolved with `WITH RECURSIVE` so every line
  rolls up to the customer's original order.
- **Month-end stock** is rebuilt backwards from today's on-hand: opening = on-hand − all movements; closing(m) =
  opening + cumulative movements to month m. Only for items whose ledger reconciles.
- **OTIF** counts a split order as a failure even while its backorder is open A first version left open orders out of the
  denominator, which hid the worst failures (backorders open for years) and showed 93.2%; the corrected figure is 88.9%.
