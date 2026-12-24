"""KPI reconciliation for the native Power BI report: DAX vs SQL/Python.

    python python/make_reconciliation_checklist.py     # writes checks.json (+ the checklist)

1. Computes each expected value with SQL against build/supply_chain.duckdb (run_pipeline.py first).
2. Writes powerbi/reconciliation/checks.json: one DAX query per check.
3. powerbi/reconciliation/run_checks.ps1 runs those queries against the open report and writes
   results.csv. Run this script again afterwards to fill the Pass column and the sign-off.
"""
from __future__ import annotations

import csv
import json
import os
from pathlib import Path

import duckdb

REPO = Path(__file__).resolve().parents[1]
REC = REPO / "powerbi" / "reconciliation"
OUT_MD = REPO / "powerbi" / "KPI_RECONCILIATION_CHECKLIST.md"


def yr(y):
    return f"dim_date[year] = {y}"


EXC = 'dim_stock_item[ledger_status] = "Ledger exception"'
REC_ = 'dim_stock_item[ledger_status] = "Reconciles"'
SUP = "dim_supplier[supplier_name]"

# label, measure, DAX filters, SQL returning one value, kind
CHECKS = [
    ("Customer orders, all", "Customer Orders", [], "SELECT COUNT(*) FROM fact_customer_orders", "count"),
    ("OTIF rate, all", "OTIF Rate", [], "SELECT AVG(is_otif::DOUBLE) FROM fact_customer_orders", "pct"),
    ("OTIF rate 2015", "OTIF Rate", [yr(2015)],
     "SELECT AVG(is_otif::DOUBLE) FROM fact_customer_orders WHERE year(order_date)=2015", "pct"),
    ("In-full rate, all", "In-Full Rate", [], "SELECT 1-AVG(is_split::DOUBLE) FROM fact_customer_orders", "pct"),
    ("First-delivery on-time rate", "First Delivery On-Time Rate", [],
     "SELECT AVG(is_first_delivery_on_time::DOUBLE) FROM fact_customer_orders", "pct"),
    ("Split orders 2014", "Split Orders", [yr(2014)],
     "SELECT SUM(is_split) FROM fact_customer_orders WHERE year(order_date)=2014", "count"),
    ("Backordered lines, all", "Backordered Lines", [], "SELECT SUM(is_backorder_line) FROM fact_order_lines", "count"),
    ("Backorder line share, 9 exception items", "Backorder Line Share", [EXC],
     "SELECT SUM(CASE WHEN i.ledger_status='Ledger exception' THEN 1 ELSE 0 END)::DOUBLE/COUNT(*) FROM fact_order_lines f "
     "JOIN dim_stock_item i USING (stock_item_id) WHERE f.is_backorder_line=1", "pct"),
    ("Open backorders", "Open Backorders", [],
     "SELECT COUNT(DISTINCT order_id) FROM fact_order_lines WHERE is_open=1 AND order_type='Backorder'", "count"),
    ("Open backorder value", "Open Backorder Value", [],
     "SELECT SUM(line_value) FROM fact_order_lines WHERE is_open=1 AND order_type='Backorder'", "usd"),
    ("Customers waiting on a backorder", "Customers Waiting", [],
     "SELECT COUNT(DISTINCT customer_id) FROM fact_order_lines WHERE is_open=1 AND order_type='Backorder'", "count"),
    ("Median days to complete a split order", "Median Days to Complete (split)", [],
     "SELECT MEDIAN(days_to_complete) FROM fact_customer_orders WHERE is_split=1", "pct"),
    ("Average days to complete a split order", "Avg Days to Complete (split)", [],
     "SELECT AVG(days_to_complete) FROM fact_customer_orders WHERE is_split=1", "pct"),
    ("Items", "Items", [], "SELECT COUNT(*) FROM dim_stock_item", "count"),
    ("Ledger exception items", "Ledger Exception Items", [],
     "SELECT COUNT(*) FROM dim_stock_item WHERE ledger_status='Ledger exception'", "count"),
    ("Inventory value", "Inventory Value", [], "SELECT SUM(inventory_value) FROM dim_stock_item", "usd"),
    ("Excess inventory value", "Excess Inventory Value", [], "SELECT SUM(excess_value) FROM dim_stock_item", "usd"),
    ("Excess share", "Excess Share", [], "SELECT SUM(excess_value)/SUM(inventory_value) FROM dim_stock_item", "pct"),
    ("Median days of supply (reconciling items)", "Median Days of Supply", [],
     "SELECT MEDIAN(days_of_supply) FROM dim_stock_item WHERE ledger_status='Reconciles'", "pct6"),
    ("Annualised turnover 2015", "Annualised Turnover", [yr(2015)],
     "SELECT annualised_turnover FROM a09_inventory_turnover WHERE year=2015", "pct"),
    ("Annualised turnover 2016 (Jan-May)", "Annualised Turnover", [yr(2016)],
     "SELECT annualised_turnover FROM a09_inventory_turnover WHERE year=2016", "pct"),
    ("Revenue, all", "Revenue", [], "SELECT SUM(revenue) FROM fact_sales_lines", "usd"),
    ("Gross margin %, all", "Gross Margin %", [], "SELECT SUM(gross_profit)/SUM(revenue) FROM fact_sales_lines", "pct"),
    ("Procurement spend, all", "Procurement Spend", [], "SELECT SUM(ordered_spend) FROM fact_purchase_lines", "usd"),
    ("Procurement spend 2015", "Procurement Spend", [yr(2015)],
     "SELECT SUM(ordered_spend) FROM fact_purchase_lines WHERE year(order_date)=2015", "usd"),
    ("Exception spend share", "Exception Spend Share", [],
     "SELECT SUM(CASE WHEN i.ledger_status='Ledger exception' THEN ordered_spend END)/SUM(ordered_spend) "
     "FROM fact_purchase_lines p JOIN dim_stock_item i USING (stock_item_id)", "pct"),
    ("Supplier spend share, Fabrikam", "Supplier Spend Share", [f'{SUP} = "Fabrikam, Inc."'],
     "SELECT spend_share FROM a05_supplier_scorecard WHERE supplier_name='Fabrikam, Inc.'", "pct"),
    ("Average actual lead days", "Avg Actual Lead Days", [], "SELECT AVG(actual_lead_days) FROM fact_purchase_lines", "pct"),
    ("Average item-master lead days", "Avg Master Lead Days", [], "SELECT AVG(master_lead_days) FROM fact_purchase_lines", "pct"),
    ("Received units, 9 exception items", "Received Units (ledger)", [EXC],
     "SELECT SUM(receipt_units) FROM dim_stock_item WHERE ledger_status='Ledger exception'", "count"),
]
TOL = {"usd": 0.01, "pct": 1e-9, "pct6": 1e-6, "count": 0}
SHOW = {"usd": lambda v: f"${v:,.2f}", "pct": lambda v: f"{v:,.6f}", "pct6": lambda v: f"{v:,.4f}",
        "count": lambda v: f"{v:,.0f}"}


def main():
    os.chdir(REPO)
    con = duckdb.connect(str(REPO / "build" / "supply_chain.duckdb"), read_only=True)
    checks = []
    for i, (label, measure, filters, sql, kind) in enumerate(CHECKS, start=1):
        exp = float(con.execute(sql).fetchone()[0])
        args = "".join(f", {f}" for f in filters)
        checks.append({"id": f"C{i:02d}", "label": label, "measure": measure, "expected": exp,
                       "tolerance": TOL[kind], "kind": kind,
                       "dax": f'EVALUATE ROW("v", CALCULATE([{measure}]{args}))'})
    REC.mkdir(parents=True, exist_ok=True)
    (REC / "checks.json").write_text(json.dumps(checks, indent=2), encoding="utf-8")

    results, run_at, version = {}, None, None
    res_path = REC / "results.csv"
    if res_path.exists():
        with res_path.open(encoding="utf-8-sig") as fh:
            for r in csv.DictReader(fh):
                results[r["id"]] = r
                run_at, version = r["run_at"], r["pbi_version"]

    lines = ["# KPI reconciliation checklist: Power BI (DAX) vs SQL / Python", "",
             "Each row runs one DAX query against the native report (`powerbi/SupplyChainOps/`) and compares it",
             "with the same figure computed in SQL (`build/supply_chain.duckdb`).", "",
             "How to run it:", "",
             "1. `python python/run_pipeline.py`, then `python python/make_reconciliation_checklist.py`.",
             "2. Open `powerbi/SupplyChainOps/SupplyChainOps.pbip` in Power BI Desktop and click **Refresh**.",
             "3. `powershell -ExecutionPolicy Bypass -File powerbi\\reconciliation\\run_checks.ps1`",
             "4. `python python/make_reconciliation_checklist.py` again to fill the Pass column.", "",
             "Tolerance: $0.01 for amounts, exact for counts, 1e-9 for ratios and averages (1e-6 for days of supply).",
             "", "| ID | Check | Measure | Expected (SQL) | Power BI (DAX) | Pass |", "|---|---|---|---|---|---|"]
    passed = 0
    for c in checks:
        r = results.get(c["id"])
        got, ok = "not run", ""
        if r and r["value"] != "":
            v = float(r["value"])
            got = SHOW[c["kind"]](v)
            okb = abs(v - c["expected"]) <= c["tolerance"] + 1e-12
            ok = "✅" if okb else "❌"
            passed += okb
        elif r:
            got, ok = f"error: {r['error'][:60]}", "❌"
        lines.append(f"| {c['id']} | {c['label']} | {c['measure']} | {SHOW[c['kind']](c['expected'])} | {got} | {ok} |")
    lines += ["", "## Sign-off", ""]
    lines.append(f"**{passed}/{len(checks)} checks passed** on {run_at}, Power BI Desktop {version}."
                 if results else "Not run yet.")
    OUT_MD.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"{len(checks)} checks; passed {passed}" + ("" if results else " (no results.csv yet)"))


if __name__ == "__main__":
    main()
