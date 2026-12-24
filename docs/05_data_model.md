# 05 · Data model and architecture

```mermaid
erDiagram
    dim_date ||--o{ fact_order_lines : order_date
    dim_date ||--o{ fact_customer_orders : order_date
    dim_date ||--o{ fact_purchase_lines : order_date
    dim_date ||--o{ fact_sales_lines : invoice_date
    dim_date ||--o{ fact_inventory_monthly : month_start
    dim_stock_item ||--o{ fact_order_lines : stock_item_id
    dim_stock_item ||--o{ fact_purchase_lines : stock_item_id
    dim_stock_item ||--o{ fact_sales_lines : stock_item_id
    dim_stock_item ||--o{ fact_inventory_monthly : stock_item_id
    dim_customer ||--o{ fact_order_lines : customer_id
    dim_customer ||--o{ fact_customer_orders : customer_id
    dim_customer ||--o{ fact_sales_lines : customer_id
    dim_supplier ||--o{ fact_purchase_lines : supplier_id
```
Five fact tables at different grains share conformed dimensions (a "galaxy" schema). All relationships are
many-to-one, single direction. `dim_stock_item` does not link to `dim_supplier` (that would create a second path
from supplier to purchase lines). Disconnected helper tables: `a04`, `a06`, `a08`, `a09` (pre-aggregated, used on
one visual each) and `param_carrying_cost` (what-if slicer).

```mermaid
flowchart LR
  A[SQL Server 2025\nWideWorldImporters] -->|pyodbc extract| B[Parquet]
  B --> C[(DuckDB\nlocal, tested)]
  B -. PUT + COPY INTO .-> D[(Snowflake\nprepared, untested)]
  C --> E{22 SQL checks\n9 pytest}
  E --> F[Parquet] --> G[Power BI\n30/30 DAX checks]
```
