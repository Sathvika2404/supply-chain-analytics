# Supply Chain & Procurement Analytics

**SQL · DuckDB · Snowflake-ready ELT · Power BI · DAX · Python tests**

An ELT pipeline and operational dashboard for a (simulated) US wholesale distributor (Microsoft's
WideWorldImporters, Jan 2013 – May 2016): fulfilment, backorders, inventory health, procurement and suppliers,
plus a stock-ledger reconciliation that turned out to be the main story.

> **Data note:** WideWorldImporters is simulated. The findings describe the simulation. The methods, and the habit of
> reporting anomalies instead of cleaning them away, are the point.

## Executive summary
- **OTIF is 88.9%** across 66,057 customer orders. First shipments are almost never late (99.98%); every failure is
  a split order with a backorder, and delivered backorders were late 99.9% of the time.
- **Nine of 227 items cause 97.8% of backordered lines.** 3,080 backorders worth $5.35M are still open (median age
  393 days), affecting 653 of 663 customers.
- **The same nine items take 99.97% of $946.7M procurement spend, and their stock ledger doesn't reconcile:**
  139.4M units booked as received vs 378.5K sold, yet 251 on hand. The other 218 items reconcile exactly.
- **The rest of the range is overstocked:** median 15.7 years of supply; $449.3M of $475.3M (94.5%) is beyond 12
  months of demand; annualised turnover 0.04–0.06×.
- **Planning data is stale:** suppliers deliver in 1–3 days, the item master says 2–20. Two suppliers hold 99.98% of
  spend.
- **Proposals:** reconcile the nine items before buying more, clear the backorder queue, reduce excess stock,
  refresh lead times, add a second source ([docs/08](docs/08_recommendations.md)).

## Dashboard (native Power BI, PBIP)
`powerbi/SupplyChainOps/SupplyChainOps.pbip`: Executive Overview · Fulfilment & Backorders · Inventory Health
(what-if carrying-cost slicer) · Procurement & Suppliers · Stock Ledger Exceptions · Item Detail (drill-through).
**30/30** DAX measures reconcile with SQL ([checklist](powerbi/KPI_RECONCILIATION_CHECKLIST.md)).

## Architecture
```
SQL Server (WideWorldImporters .bak) ─► etl/extract_wwi.py ─► Parquet ─► DuckDB (tested)  ─► Power BI
                                                                      └► Snowflake (SQL generated, not yet run)
```
Star schema with five fact tables at different grains ([docs/05](docs/05_data_model.md)).

## Tested locally vs needs Snowflake
| Component | DuckDB (local) | Snowflake |
|---|---|---|
| Load raw Parquet | ✅ run | `snowflake/sql/01_load.sql` generated + parsed; not run |
| Staging, model, analysis SQL | ✅ run, 15/15 checks | `02_build.sql` transpiled by sqlglot + parsed; not run |
| Result parity | ✅ pytest 9/9 | Compare `outputs/results.json` after running (steps in `snowflake/README.md`) |

## Reproduce
```powershell
python -m venv .venv; .venv\Scripts\pip install -r requirements.txt
# restore data/raw/WideWorldImporters-Full.bak to a local SQL Server, then
python etl/extract_wwi.py         # or skip: data/extract/ is committed
python python/run_pipeline.py
pytest -q
```

## Repository map
| Path | Contents |
|---|---|
| `etl/` | SQL Server → Parquet extract |
| `sql/` | sources, staging, model, `03_analysis/a01–a09`, validation |
| `python/` | pipeline runner, reconciliation generator |
| `snowflake/` | setup, transpiler, generated SQL, how-to |
| `powerbi/` | PBIP report, Power Query, `measures.dax`, theme, reconciliation, build guide |
| `docs/` | 01 problem … 10 testing |
| `learning/` | walkthrough, interview Q&A, exercises, skills checklist, pitch, resume bullets |

## Documentation
[Problem](docs/01_business_problem.md) · [Dictionary](docs/02_data_dictionary.md) · [Quality](docs/03_data_quality.md) ·
[ETL](docs/04_cleaning_transformation.md) · [Model](docs/05_data_model.md) · [KPIs](docs/06_kpi_definitions.md) ·
[Findings](docs/07_findings.md) · [Recommendations](docs/08_recommendations.md) ·
[Limitations](docs/09_assumptions_limitations.md) · [Testing](docs/10_testing_validation.md)

## License and authorship
Code: MIT. Data: WideWorldImporters, MIT (Microsoft) — [DATA_LICENSE.md](DATA_LICENSE.md). Built with AI assistance —
see [AUTHORSHIP.md](AUTHORSHIP.md).
