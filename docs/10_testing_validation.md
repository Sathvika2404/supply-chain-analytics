# 10 · Testing and validation

| Layer | What | Result |
|---|---|---|
| SQL | `sql/04_validation.sql`: 15 blocking + 7 documented checks | 15/15 pass |
| Python (independent) | `tests/test_pipeline.py` recomputes from the extracted Parquet with pandas: ledger exceptions, backorder share, OTIF and in-full (own root-order resolution), open backorders, spend and share, days of supply, lead times, rebuilt stock = on-hand; plus Snowflake SQL parses and is up to date | 9/9 pass |
| Snowflake | Generated SQL parses with sqlglot's Snowflake dialect | Parsed; **not executed** on Snowflake |
| Power BI | 30 DAX queries against the live model in Power BI Desktop 2.161, compared with SQL | 30/30 pass |

## Defects found during validation
1. **OTIF overstated** (93.2% → 88.9%): open orders were excluded from the denominator, which hid the backorders open
   for years. Fixed by counting any split order as a failure.
2. **Backorder chains**: 242 backorders were themselves backordered; a one-level join would have orphaned their lines.
   Fixed with a recursive CTE; a check confirms every order resolves to a root.
3. **NULL semantics differ between engines** (`GREATEST`): handled by transpiling with sqlglot rather than hand-porting.

## Reproduce
```powershell
# restore WideWorldImporters-Full.bak to a local SQL Server, then:
python etl/extract_wwi.py
python python/run_pipeline.py
pytest -q
python snowflake/build_snowflake_sql.py
python python/make_reconciliation_checklist.py
# open powerbi/SupplyChainOps/SupplyChainOps.pbip, Refresh, then:
powershell -ExecutionPolicy Bypass -File powerbi\reconciliation\run_checks.ps1
python python/make_reconciliation_checklist.py
```
