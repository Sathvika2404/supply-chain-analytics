# 02 · Technical decisions and why

| Decision | Why | Alternative considered |
|---|---|---|
| ELT: extract raw, transform in SQL | One transformation layer that runs on DuckDB and Snowflake | Transform in pandas (not portable to a warehouse) |
| DuckDB locally | Free, fast, reads Parquet directly, close to Snowflake SQL | Postgres (more setup), Snowflake trial (needs an account) |
| Transpile with sqlglot instead of keeping two copies | Copies drift; sqlglot also fixes semantic differences such as NULL handling in `GREATEST` | Hand-maintained Snowflake copy |
| Customer order = root of a backorder chain | OTIF is about the customer's order, not each shipment | Count every order row (double-counts backorders) |
| Split order = OTIF failure even if still open | Excluding open orders hid the worst failures (93.2% vs 88.9%) | Exclude open orders |
| Flag ledger exceptions, don't delete them | They are the biggest finding; deleting would hide $946M of spend | Drop "bad" items |
| Month-end stock rebuilt backwards from on-hand | No stock snapshots exist; on-hand + movements is exact for reconciling items | Use opening balances (none in the data) |
| Galaxy schema, no item→supplier relationship | Avoids two filter paths from supplier to purchase lines | Snowflake schema item→supplier |
| Carrying cost as a what-if slicer | It's an assumption; the user should see and change it | Hard-coded 25% |
