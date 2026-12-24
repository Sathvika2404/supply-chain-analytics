-- 00 · Sources (DuckDB only). Registers the extracted Parquet files as raw tables.
-- In Snowflake the same raw tables are created by snowflake/01_load.sql (COPY INTO from a stage);
-- every file from 01_staging.sql onwards is shared by both engines.
CREATE OR REPLACE TABLE raw_suppliers               AS SELECT * FROM read_parquet('{EXTRACT}/suppliers.parquet');
CREATE OR REPLACE TABLE raw_purchase_orders         AS SELECT * FROM read_parquet('{EXTRACT}/purchase_orders.parquet');
CREATE OR REPLACE TABLE raw_purchase_order_lines    AS SELECT * FROM read_parquet('{EXTRACT}/purchase_order_lines.parquet');
CREATE OR REPLACE TABLE raw_supplier_transactions   AS SELECT * FROM read_parquet('{EXTRACT}/supplier_transactions.parquet');
CREATE OR REPLACE TABLE raw_stock_items             AS SELECT * FROM read_parquet('{EXTRACT}/stock_items.parquet');
CREATE OR REPLACE TABLE raw_stock_item_groups       AS SELECT * FROM read_parquet('{EXTRACT}/stock_item_groups.parquet');
CREATE OR REPLACE TABLE raw_stock_item_holdings     AS SELECT * FROM read_parquet('{EXTRACT}/stock_item_holdings.parquet');
CREATE OR REPLACE TABLE raw_stock_item_transactions AS SELECT * FROM read_parquet('{EXTRACT}/stock_item_transactions.parquet');
CREATE OR REPLACE TABLE raw_orders                  AS SELECT * FROM read_parquet('{EXTRACT}/orders.parquet');
CREATE OR REPLACE TABLE raw_order_lines             AS SELECT * FROM read_parquet('{EXTRACT}/order_lines.parquet');
CREATE OR REPLACE TABLE raw_invoices                AS SELECT * FROM read_parquet('{EXTRACT}/invoices.parquet');
CREATE OR REPLACE TABLE raw_invoice_lines           AS SELECT * FROM read_parquet('{EXTRACT}/invoice_lines.parquet');
CREATE OR REPLACE TABLE raw_customers               AS SELECT * FROM read_parquet('{EXTRACT}/customers.parquet');
-- Calendar seed (engine-specific: Snowflake uses GENERATOR in snowflake/01_load.sql)
CREATE OR REPLACE TABLE raw_calendar AS
SELECT CAST(d AS DATE) AS calendar_date FROM range(DATE '2013-01-01', DATE '2016-06-01', INTERVAL 1 DAY) AS t(d);
