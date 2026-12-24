"""Build the supply-chain warehouse in DuckDB, validate it, and export Parquet and CSV outputs.

    python python/run_pipeline.py

Runs sql/00_sources_duckdb.sql (DuckDB only), then the portable files 01_staging, 02_model, 03_analysis/*,
04_validation (the same files run in Snowflake after snowflake/01_load.sql). Fails if any 'error' check fails.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import duckdb

ROOT = Path(__file__).resolve().parents[1]
SQL = ROOT / "sql"
DB = ROOT / "build" / "supply_chain.duckdb"
PROCESSED = ROOT / "data" / "processed"
TABLES_OUT = ROOT / "outputs" / "tables"

PORTABLE = ["01_staging.sql", "02_model.sql"] + [f"03_analysis/{p.name}" for p in sorted((SQL / "03_analysis").glob("*.sql"))] \
    + ["04_validation.sql"]
MODEL_EXPORTS = ["dim_date", "dim_supplier", "dim_customer", "dim_stock_item", "fact_order_lines",
                 "fact_customer_orders", "fact_purchase_lines", "fact_sales_lines", "fact_inventory_monthly",
                 "a02_backorder_by_item", "a04_inventory_health", "a06_lead_time_gap", "a08_late_delivery_distribution", "a09_inventory_turnover"]


def portable_files() -> list[Path]:
    return [SQL / f for f in PORTABLE]


def build(con: duckdb.DuckDBPyConnection) -> None:
    extract = (ROOT / "data" / "extract").as_posix()
    con.execute((SQL / "00_sources_duckdb.sql").read_text(encoding="utf-8").replace("{EXTRACT}", extract))
    for path in portable_files():
        con.execute(path.read_text(encoding="utf-8"))


def scalar(con, sql):
    v = con.execute(sql).fetchone()[0]
    from decimal import Decimal
    return float(v) if isinstance(v, (Decimal, float)) else v


def results(con) -> dict:
    q = lambda s: scalar(con, s)  # noqa: E731
    return {
        "snapshot_date": str(q("SELECT snapshot_date FROM params")),
        "items": q("SELECT COUNT(*) FROM dim_stock_item"),
        "ledger_exception_items": q("SELECT COUNT(*) FROM dim_stock_item WHERE ledger_status = 'Ledger exception'"),
        "customer_orders": q("SELECT COUNT(*) FROM fact_customer_orders"),
        "orders_all": q("SELECT COUNT(*) FROM stg_orders"),
        "order_lines": q("SELECT COUNT(*) FROM fact_order_lines"),
        "otif_rate": q("SELECT AVG(CAST(is_otif AS DOUBLE)) FROM fact_customer_orders"),
        "in_full_rate": q("SELECT 1 - AVG(CAST(is_split AS DOUBLE)) FROM fact_customer_orders"),
        "first_delivery_on_time_rate": q("SELECT AVG(CAST(is_first_delivery_on_time AS DOUBLE)) FROM fact_customer_orders"),
        "split_orders": q("SELECT SUM(is_split) FROM fact_customer_orders"),
        "backorder_lines": q("SELECT SUM(is_backorder_line) FROM fact_order_lines"),
        "backorder_line_share_exception_items": q("""SELECT SUM(CASE WHEN i.ledger_status='Ledger exception' THEN 1 ELSE 0 END)*1.0/COUNT(*)
            FROM fact_order_lines f JOIN dim_stock_item i USING (stock_item_id) WHERE f.is_backorder_line = 1"""),
        "backorder_order_late_rate": q("""SELECT AVG(CAST(1 - is_on_time AS DOUBLE)) FROM (SELECT order_id, MIN(is_on_time) is_on_time
            FROM fact_order_lines WHERE order_type='Backorder' AND delivered_date IS NOT NULL GROUP BY order_id)"""),
        "non_backorder_order_late_rate": q("""SELECT AVG(CAST(1 - is_on_time AS DOUBLE)) FROM (SELECT order_id, MIN(is_on_time) is_on_time
            FROM fact_order_lines WHERE order_type<>'Backorder' AND delivered_date IS NOT NULL GROUP BY order_id)"""),
        "avg_days_to_complete_split": q("SELECT AVG(days_to_complete) FROM fact_customer_orders WHERE is_split = 1"),
        "median_days_to_complete_split": q("SELECT MEDIAN(days_to_complete) FROM fact_customer_orders WHERE is_split = 1"),
        "open_orders": q("SELECT COUNT(*) FROM fact_order_lines WHERE is_open = 1"),
        "open_customer_orders": q("SELECT SUM(is_open) FROM fact_customer_orders"),
        "open_backorders": q("SELECT COUNT(DISTINCT order_id) FROM fact_order_lines WHERE is_open = 1 AND order_type = 'Backorder'"),
        "open_backorder_value": q("SELECT SUM(line_value) FROM fact_order_lines WHERE is_open = 1 AND order_type = 'Backorder'"),
        "open_backorder_median_age_days": q("""SELECT MEDIAN(DATEDIFF('day', order_date, (SELECT snapshot_date FROM params)))
            FROM (SELECT DISTINCT order_id, order_date FROM fact_order_lines WHERE is_open = 1 AND order_type = 'Backorder')"""),
        "open_backorders_over_365_days": q("""SELECT COUNT(*) FROM (SELECT DISTINCT order_id, order_date FROM fact_order_lines
            WHERE is_open = 1 AND order_type = 'Backorder') WHERE DATEDIFF('day', order_date, DATE '2016-05-31') > 365"""),
        "open_backorder_customers": q("SELECT COUNT(DISTINCT customer_id) FROM fact_order_lines WHERE is_open = 1 AND order_type = 'Backorder'"),
        "procurement_spend": q("SELECT SUM(ordered_spend) FROM fact_purchase_lines"),
        "procurement_spend_share_exception_items": q("""SELECT SUM(CASE WHEN i.ledger_status='Ledger exception' THEN ordered_spend END)/SUM(ordered_spend)
            FROM fact_purchase_lines p JOIN dim_stock_item i USING (stock_item_id)"""),
        "revenue": q("SELECT SUM(revenue) FROM fact_sales_lines"),
        "revenue_share_exception_items": q("""SELECT SUM(CASE WHEN i.ledger_status='Ledger exception' THEN revenue END)/SUM(revenue)
            FROM fact_sales_lines s JOIN dim_stock_item i USING (stock_item_id)"""),
        "gross_profit": q("SELECT SUM(gross_profit) FROM fact_sales_lines"),
        "exception_receipt_units": q("SELECT SUM(receipt_units) FROM dim_stock_item WHERE ledger_status='Ledger exception'"),
        "exception_issue_units": q("SELECT SUM(issue_units) FROM dim_stock_item WHERE ledger_status='Ledger exception'"),
        "exception_on_hand_units": q("SELECT SUM(on_hand_units) FROM dim_stock_item WHERE ledger_status='Ledger exception'"),
        "inventory_value": q("SELECT SUM(inventory_value) FROM dim_stock_item"),
        "excess_value": q("SELECT SUM(excess_value) FROM dim_stock_item"),
        "median_days_of_supply_reconciling": q("SELECT MEDIAN(days_of_supply) FROM dim_stock_item WHERE ledger_status='Reconciles'"),
        "supplier_count_used": q("SELECT COUNT(*) FROM a05_supplier_scorecard"),
        "top2_supplier_spend_share": q("SELECT SUM(spend_share) FROM (SELECT spend_share FROM a05_supplier_scorecard ORDER BY spend_share DESC LIMIT 2)"),
        "po_on_time_rate": q("SELECT AVG(CAST(is_on_time AS DOUBLE)) FROM fact_purchase_lines"),
        "avg_actual_lead_days": q("SELECT AVG(actual_lead_days) FROM fact_purchase_lines"),
        "avg_promised_lead_days": q("SELECT AVG(expected_lead_days) FROM fact_purchase_lines"),
        "avg_master_lead_days": q("SELECT AVG(master_lead_days) FROM fact_purchase_lines"),
    }


def export(con) -> None:
    PROCESSED.mkdir(parents=True, exist_ok=True)
    TABLES_OUT.mkdir(parents=True, exist_ok=True)
    for t in MODEL_EXPORTS:
        con.execute(f"COPY (SELECT * FROM {t}) TO '{(PROCESSED / f'{t}.parquet').as_posix()}' (FORMAT PARQUET)")
    for p in sorted((SQL / "03_analysis").glob("*.sql")):
        t = p.stem
        con.execute(f"COPY (SELECT * FROM {t} ORDER BY ALL) TO '{(TABLES_OUT / f'{t}.csv').as_posix()}' (HEADER)")
    con.execute(f"COPY (SELECT * FROM validation_results) TO '{(TABLES_OUT / 'validation_results.csv').as_posix()}' (HEADER)")


def main() -> int:
    DB.parent.mkdir(parents=True, exist_ok=True)
    if DB.exists():
        DB.unlink()
    con = duckdb.connect(str(DB))
    build(con)
    v = con.execute("SELECT check_name, severity, failures FROM validation_results").fetchall()
    errors = [r for r in v if r[1] == "error" and r[2] != 0]
    print(f"Validation: {sum(1 for r in v if r[1] == 'error' and r[2] == 0)} passed, "
          f"{sum(1 for r in v if r[1] == 'warn')} warnings (documented), {len(errors)} errors")
    for r in errors:
        print("  FAILED:", r)
    if errors:
        return 1
    export(con)
    res = results(con)
    res["validation"] = [{"check_name": a, "severity": b, "failures": int(c)} for a, b, c in v]
    (ROOT / "outputs" / "results.json").write_text(json.dumps(res, indent=2, default=str), encoding="utf-8")
    for k, val in res.items():
        if k != "validation":
            print(f"  {k}: {val}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
