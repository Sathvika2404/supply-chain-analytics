# 06 · KPI definitions

| KPI | Definition | SQL | DAX |
|---|---|---|---|
| OTIF rate | Customer orders shipped complete in one delivery on or before the expected date ÷ customer orders (split = fail; unshipped orders not yet due excluded) | fact_customer_orders.is_otif | `OTIF Rate` |
| In-full rate | 1 − split customer orders ÷ customer orders | is_split | `In-Full Rate` |
| First-delivery on-time rate | First shipment on or before expected date | is_first_delivery_on_time | `First Delivery On-Time Rate` |
| Backordered lines | Lines in backorder orders | is_backorder_line | `Backordered Lines` |
| Days to complete | Order date → last delivery of the order and its backorders | days_to_complete | `Median/Avg Days to Complete (split)` |
| Open backorders | Backorder orders not invoiced at 31 May 2016 | is_open | `Open Backorders` |
| Inventory value | On hand × current cost | dim_stock_item.inventory_value | `Inventory Value` |
| Days of supply | On hand ÷ average daily units issued (last 365 days) | days_of_supply | `Median Days of Supply` |
| Excess inventory | Stock beyond 365 days of demand × cost | excess_value | `Excess Inventory Value` |
| Inventory turnover | COGS ÷ average month-end inventory value (reconciling items) | a09 | `Inventory Turnover`, `Annualised Turnover` |
| Days inventory outstanding | 365 ÷ annualised turnover | a09 | `Days Inventory Outstanding` |
| Carrying cost (scenario) | Excess × assumed rate (slicer, default 20%) | — | `Annual Carrying Cost of Excess (scenario)` |
| Procurement spend | Ordered outers × expected price per outer | ordered_spend | `Procurement Spend` |
| Supplier on-time rate | PO lines received by the promised date | is_on_time | `Supplier On-Time Rate` |
| Lead time (actual / promised / master) | Order → receipt / order → expected date / item master | fact_purchase_lines | `Avg … Lead Days` |
| Unit fill rate (supplier) | Received outers ÷ ordered outers | | `Unit Fill Rate` |
| Ledger status | Reconciles if on-hand − all movements ≥ 0 | dim_stock_item.ledger_status | `Ledger Exception Items` |

Carrying cost is an assumption for sizing, never presented as an observed cost.
