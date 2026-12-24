# Running the warehouse on Snowflake

**Status: prepared, not yet executed on Snowflake.** Everything below was generated and checked locally:

| Component | Tested locally (DuckDB 2.0.1) | Needs a Snowflake run |
|---|---|---|
| Staging, star schema, 9 analyses, 22 validation checks | ✅ runs, 15/15 blocking checks pass | ✅ |
| Snowflake SQL (`sql/02_build.sql`), transpiled with sqlglot 30.41 | ✅ generated and parses as Snowflake SQL | ✅ |
| Raw-table DDL and `COPY INTO` (`sql/01_load.sql`) | ✅ generated from the Parquet schemas | ✅ |
| Calendar seed with `GENERATOR` | ☐ Snowflake-only | ✅ |

## Steps
1. Create a Snowflake account (a free trial works; nothing here needs a paid feature).
2. Run `snowflake/00_setup.sql` in a worksheet.
3. Upload the extract (SnowSQL or Snowflake CLI, from the repository root):
   `PUT file://data/extract/*.parquet @wwi_stage AUTO_COMPRESS = FALSE;`
4. Run `snowflake/sql/01_load.sql`, then `snowflake/sql/02_build.sql`.
5. Check `SELECT * FROM validation_results;`: every `error` row must show 0 failures, and the `warn` counts
   should match `outputs/tables/validation_results.csv`.
6. Compare a few results with the DuckDB outputs, for example:
   `SELECT AVG(is_otif) FROM fact_customer_orders;` (DuckDB: 0.8893) and
   `SELECT COUNT(*) FROM dim_stock_item WHERE ledger_status = 'Ledger exception';` (9).

## Known differences to watch
- `GREATEST` ignores NULLs in DuckDB but returns NULL in Snowflake; the transpiler uses `GREATEST_IGNORE_NULLS`.
- `DATEDIFF('day', a, b)` becomes `DATEDIFF(DAY, a, b)`.
- Integer division: both engines return decimals for `/` here because one side is always decimal or `* 1.0`.
- Column names are upper-cased in Snowflake (unquoted); the shared SQL never quotes identifiers.

## Regenerate after changing `sql/`
`python snowflake/build_snowflake_sql.py` (a test fails if the committed files are out of date).
