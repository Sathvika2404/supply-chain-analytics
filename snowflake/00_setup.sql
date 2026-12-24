-- Snowflake setup (run once, as a role that can create warehouses and databases).
-- X-Small with 60-second auto-suspend keeps a trial account's credit use minimal.
CREATE WAREHOUSE IF NOT EXISTS portfolio_wh WAREHOUSE_SIZE = 'XSMALL' AUTO_SUSPEND = 60 AUTO_RESUME = TRUE
    INITIALLY_SUSPENDED = TRUE;
CREATE DATABASE IF NOT EXISTS supply_chain;
CREATE SCHEMA IF NOT EXISTS supply_chain.wwi;
USE WAREHOUSE portfolio_wh;
USE SCHEMA supply_chain.wwi;
CREATE OR REPLACE FILE FORMAT parquet_ff TYPE = PARQUET;
CREATE OR REPLACE STAGE wwi_stage FILE_FORMAT = parquet_ff;

-- Upload the extract from SnowSQL or the Snowflake CLI (run from the repository root):
--   PUT file://data/extract/*.parquet @wwi_stage AUTO_COMPRESS = FALSE;
-- Then run snowflake/sql/01_load.sql and snowflake/sql/02_build.sql.
