# 01 · Business problem, objectives and stakeholders

## Context
Wide World Importers (simulated) is a US wholesale distributor of novelty goods, packaging and clothing: 227 stock
items, 13 suppliers, 663 customers, January 2013 – May 2016. Operations leadership sees two complaints at once:
customers say orders arrive incomplete, and finance says too much cash is tied up in stock.

## Business questions
1. How often do customer orders ship on time and in full (OTIF)? What breaks it? (fulfilment)
2. Which items cause backorders, and how long do customers wait? (stockouts)
3. How much inventory do we hold relative to demand? How fast does it turn? (inventory health)
4. Where does procurement spend go, and do suppliers deliver as planned? (supplier performance, lead times)
5. Does the stock ledger reconcile: do receipts minus issues explain the stock on hand? (data integrity)

## Stakeholders
| Stakeholder | Need | Delivered as |
|---|---|---|
| Head of Operations | OTIF trend and causes | Executive Overview, Fulfilment & Backorders |
| Customer service | Which customers are waiting and for what | Open-backorder table, drill-through |
| Inventory planning | Over/under-stocked items, reorder settings, lead times | Inventory Health, lead-time chart |
| Procurement | Spend, supplier concentration, supplier on-time | Procurement & Suppliers |
| Finance / internal audit | Value tied up in stock; ledger exceptions | Inventory Health, Stock Ledger Exceptions |

## Success criteria
- KPIs defined once in SQL and reproduced exactly in Power BI (30/30 reconciliation).
- The warehouse runs locally (DuckDB) and has a documented path to Snowflake.
- Every finding is traceable to a query; proposals are labelled as proposals.
