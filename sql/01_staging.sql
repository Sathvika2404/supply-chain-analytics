-- 01 · Staging: types, names and derived flags. Portable SQL (runs on DuckDB and Snowflake).
-- Snapshot date of the source system: 2016-05-31 (last day with transactions).

CREATE OR REPLACE TABLE stg_orders AS
WITH backorders AS (
    SELECT BackorderOrderID AS order_id, OrderID AS parent_order_id
    FROM raw_orders WHERE BackorderOrderID IS NOT NULL
)
SELECT o.OrderID                              AS order_id,
       o.CustomerID                           AS customer_id,
       CAST(o.OrderDate AS DATE)              AS order_date,
       CAST(o.ExpectedDeliveryDate AS DATE)   AS expected_delivery_date,
       CAST(o.PickingCompletedWhen AS TIMESTAMP) AS picking_completed_at,
       o.BackorderOrderID                     AS backorder_order_id,
       b.parent_order_id,
       CASE WHEN b.order_id IS NOT NULL THEN 'Backorder'
            WHEN o.BackorderOrderID IS NOT NULL THEN 'Split (part shipped)'
            ELSE 'Complete' END               AS order_type
FROM raw_orders o
LEFT JOIN backorders b ON b.order_id = o.OrderID;

CREATE OR REPLACE TABLE stg_invoices AS
SELECT InvoiceID AS invoice_id, OrderID AS order_id, CustomerID AS customer_id,
       CAST(InvoiceDate AS DATE)                AS invoice_date,
       CAST(ConfirmedDeliveryTime AS TIMESTAMP) AS delivered_at,
       CAST(ConfirmedDeliveryTime AS DATE)      AS delivered_date
FROM raw_invoices;

CREATE OR REPLACE TABLE stg_purchase_lines AS
SELECT l.PurchaseOrderLineID                AS po_line_id,
       l.PurchaseOrderID                    AS po_id,
       h.SupplierID                         AS supplier_id,
       l.StockItemID                        AS stock_item_id,
       CAST(h.OrderDate AS DATE)            AS order_date,
       CAST(h.ExpectedDeliveryDate AS DATE) AS expected_delivery_date,
       CAST(l.LastReceiptDate AS DATE)      AS receipt_date,
       l.OrderedOuters                      AS ordered_outers,
       l.ReceivedOuters                     AS received_outers,
       l.OrderedOuters  * i.QuantityPerOuter AS ordered_units,
       l.ReceivedOuters * i.QuantityPerOuter AS received_units,
       l.ExpectedUnitPricePerOuter          AS price_per_outer,
       l.OrderedOuters * l.ExpectedUnitPricePerOuter AS ordered_spend,
       l.ReceivedOuters * l.ExpectedUnitPricePerOuter AS received_spend,
       i.LeadTimeDays                       AS master_lead_days,
       l.IsOrderLineFinalized               AS is_finalized
FROM raw_purchase_order_lines l
JOIN raw_purchase_orders h ON h.PurchaseOrderID = l.PurchaseOrderID
JOIN raw_stock_items i     ON i.StockItemID = l.StockItemID;

-- Stock movements. Quantity is signed: receipts +, issues (sales) −, stocktake adjustments ±.
CREATE OR REPLACE TABLE stg_stock_moves AS
SELECT StockItemTransactionID            AS move_id,
       StockItemID                       AS stock_item_id,
       TransactionTypeID                 AS transaction_type_id,
       CASE TransactionTypeID WHEN 10 THEN 'Issue' WHEN 11 THEN 'Receipt' WHEN 12 THEN 'Stocktake adjustment'
            ELSE 'Other' END             AS move_type,
       CAST(TransactionOccurredWhen AS DATE) AS move_date,
       Quantity                          AS quantity
FROM raw_stock_item_transactions;
