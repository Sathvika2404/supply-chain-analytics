# 02 · Data dictionary

## Extracted source tables (`data/extract/`, from WideWorldImporters)
| Table | Grain | Rows | Key columns |
|---|---|---|---|
| orders | customer order (incl. backorders) | 73,595 | OrderID, CustomerID, BackorderOrderID, OrderDate, ExpectedDeliveryDate |
| order_lines | order line | 231,412 | OrderLineID, OrderID, StockItemID, Quantity, UnitPrice, PickedQuantity |
| invoices | invoice (one per shipped order) | 70,510 | InvoiceID, OrderID, InvoiceDate, ConfirmedDeliveryTime |
| invoice_lines | invoice line | 228,265 | StockItemID, Quantity, UnitPrice, ExtendedPrice (incl. tax), LineProfit |
| purchase_orders | PO | 2,074 | PurchaseOrderID, SupplierID, OrderDate, ExpectedDeliveryDate |
| purchase_order_lines | PO line | 8,367 | StockItemID, OrderedOuters, ReceivedOuters, ExpectedUnitPricePerOuter, LastReceiptDate |
| stock_item_transactions | stock movement | 236,667 | StockItemID, TransactionTypeID (10 issue, 11 receipt, 12 stocktake), Quantity (signed) |
| stock_item_holdings | item (current) | 227 | QuantityOnHand, LastCostPrice, ReorderLevel, TargetStockLevel |
| stock_items | item | 227 | StockItemName, SupplierID, QuantityPerOuter, LeadTimeDays, UnitPrice |
| suppliers, customers, stock_item_groups, supplier_transactions, transaction_types | reference | | |

## Warehouse tables (`data/processed/`)
| Table | Grain | Notes |
|---|---|---|
| dim_date | day, 2013-01-01 – 2016-05-31 | year, quarter, month, year_month, month_start |
| dim_supplier | supplier | name, category, payment days |
| dim_customer | customer | category, buying group, city, state, sales territory |
| dim_stock_item | item | attributes + holdings + ledger reconciliation (`receipt_units`, `issue_units`, `implied_opening_units`, `ledger_status`) + demand (`issue_units_365`, `days_of_supply`, `excess_units`, `excess_value`, `stock_cover_band`) |
| fact_order_lines | order line | `customer_order_id` (root order), `order_type` (Complete / Split / Backorder), `delivered_date`, `is_open`, `is_on_time`, `days_late`, `line_value` |
| fact_customer_orders | original customer order | `is_split`, `is_otif`, `is_first_delivery_on_time`, `days_to_complete`, `order_value` |
| fact_purchase_lines | PO line | `ordered/received_units`, `ordered_spend`, `actual_lead_days`, `expected_lead_days`, `master_lead_days`, `is_on_time`, `is_short_received` |
| fact_sales_lines | invoice line | `revenue` (ex tax), `gross_profit`, `cogs` = revenue − gross profit |
| fact_inventory_monthly | item × month | receipts, issues, adjustments; `closing_units/value` (reconciling items only) |

## Key derived definitions
- **Customer order:** an order that is not itself a backorder. Backorders (and backorders of backorders, resolved
  with a recursive CTE) roll up to it.
- **Implied opening stock:** on-hand today − all recorded movements. Negative = the ledger cannot explain the stock.
- **Days of supply:** on hand ÷ (units issued in the last 365 days ÷ 365).
- **Excess:** stock beyond 365 days of demand, valued at current cost.
