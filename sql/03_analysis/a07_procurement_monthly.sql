-- a07 · Procurement spend by month and supplier, split by whether the item's ledger reconciles.
CREATE OR REPLACE TABLE a07_procurement_monthly AS
SELECT CAST(DATE_TRUNC('month', p.order_date) AS DATE) AS month, s.supplier_name, i.ledger_status,
       COUNT(*) AS po_lines, SUM(p.ordered_spend) AS ordered_spend, SUM(p.ordered_units) AS ordered_units
FROM fact_purchase_lines p
JOIN dim_supplier s   ON s.supplier_id = p.supplier_id
JOIN dim_stock_item i ON i.stock_item_id = p.stock_item_id
GROUP BY 1, 2, 3;
