# 09 · Assumptions and limitations

- **Simulated data.** WideWorldImporters is generated; its patterns (instant supplier delivery, no late POs, the
  ledger break, decades of stock) are artefacts. The analysis methods transfer; the numbers describe the simulation.
- **Inventory valued at current cost** (`LastCostPrice`); no historical cost is available, so month-end values and
  turnover use today's cost for every month.
- **Turnover only for the 218 reconciling items**; month-end stock can't be rebuilt for the 9 exception items.
- **Excess** uses one threshold (12 months of demand at the last 365 days' rate); seasonality and planned growth are
  not modelled.
- **Delivery date** = invoice `ConfirmedDeliveryTime`; 84 invoices have none (counted as not delivered for lateness).
- **OTIF** is measured against the order's own expected delivery date, not a customer-requested date.
- **Carrying cost** is an assumption on a slicer.
- **Snowflake**: the SQL is generated and syntax-checked but not executed on Snowflake (`snowflake/README.md`).
