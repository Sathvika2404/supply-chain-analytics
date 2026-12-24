# KPI reconciliation checklist: Power BI (DAX) vs SQL / Python

Each row runs one DAX query against the native report (`powerbi/SupplyChainOps/`) and compares it
with the same figure computed in SQL (`build/supply_chain.duckdb`).

How to run it:

1. `python python/run_pipeline.py`, then `python python/make_reconciliation_checklist.py`.
2. Open `powerbi/SupplyChainOps/SupplyChainOps.pbip` in Power BI Desktop and click **Refresh**.
3. `powershell -ExecutionPolicy Bypass -File powerbi\reconciliation\run_checks.ps1`
4. `python python/make_reconciliation_checklist.py` again to fill the Pass column.

Tolerance: $0.01 for amounts, exact for counts, 1e-9 for ratios and averages (1e-6 for days of supply).

| ID | Check | Measure | Expected (SQL) | Power BI (DAX) | Pass |
|---|---|---|---|---|---|
| C01 | Customer orders, all | Customer Orders | 66,057 | 66,057 | ✅ |
| C02 | OTIF rate, all | OTIF Rate | 0.889263 | 0.889263 | ✅ |
| C03 | OTIF rate 2015 | OTIF Rate | 0.884986 | 0.884986 | ✅ |
| C04 | In-full rate, all | In-Full Rate | 0.889550 | 0.889550 | ✅ |
| C05 | First-delivery on-time rate | First Delivery On-Time Rate | 0.999773 | 0.999773 | ✅ |
| C06 | Split orders 2014 | Split Orders | 2,108 | 2,108 | ✅ |
| C07 | Backordered lines, all | Backordered Lines | 7,651 | 7,651 | ✅ |
| C08 | Backorder line share, 9 exception items | Backorder Line Share | 0.978303 | 0.978303 | ✅ |
| C09 | Open backorders | Open Backorders | 3,080 | 3,080 | ✅ |
| C10 | Open backorder value | Open Backorder Value | $5,354,719.20 | $5,354,719.20 | ✅ |
| C11 | Customers waiting on a backorder | Customers Waiting | 653 | 653 | ✅ |
| C12 | Median days to complete a split order | Median Days to Complete (split) | 8.000000 | 8.000000 | ✅ |
| C13 | Average days to complete a split order | Avg Days to Complete (split) | 70.207780 | 70.207780 | ✅ |
| C14 | Items | Items | 227 | 227 | ✅ |
| C15 | Ledger exception items | Ledger Exception Items | 9 | 9 | ✅ |
| C16 | Inventory value | Inventory Value | $475,279,296.35 | $475,279,296.35 | ✅ |
| C17 | Excess inventory value | Excess Inventory Value | $449,349,962.25 | $449,349,962.25 | ✅ |
| C18 | Excess share | Excess Share | 0.945444 | 0.945444 | ✅ |
| C19 | Median days of supply (reconciling items) | Median Days of Supply | 5,731.4123 | 5,731.4123 | ✅ |
| C20 | Annualised turnover 2015 | Annualised Turnover | 0.053076 | 0.053076 | ✅ |
| C21 | Annualised turnover 2016 (Jan-May) | Annualised Turnover | 0.056110 | 0.056110 | ✅ |
| C22 | Revenue, all | Revenue | $172,261,341.20 | $172,261,341.20 | ✅ |
| C23 | Gross margin %, all | Gross Margin % | 0.497669 | 0.497669 | ✅ |
| C24 | Procurement spend, all | Procurement Spend | $946,715,166.50 | $946,715,166.50 | ✅ |
| C25 | Procurement spend 2015 | Procurement Spend | $422,434,268.10 | $422,434,268.10 | ✅ |
| C26 | Exception spend share | Exception Spend Share | 0.999672 | 0.999672 | ✅ |
| C27 | Supplier spend share, Fabrikam | Supplier Spend Share | 0.717953 | 0.717953 | ✅ |
| C28 | Average actual lead days | Avg Actual Lead Days | 1.438741 | 1.438741 | ✅ |
| C29 | Average item-master lead days | Avg Master Lead Days | 9.819768 | 9.819768 | ✅ |
| C30 | Received units, 9 exception items | Received Units (ledger) | 139,392,817 | 139,392,817 | ✅ |

## Sign-off

**30/30 checks passed** on 2026-12-23 20:15, Power BI Desktop 2.161.851.0.
