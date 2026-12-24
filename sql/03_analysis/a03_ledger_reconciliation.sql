-- a03 · Stock ledger reconciliation: do receipts − issues ± adjustments explain on-hand stock?
CREATE OR REPLACE TABLE a03_ledger_reconciliation AS
SELECT i.stock_item_id, i.stock_item_name, s.supplier_name, i.ledger_status,
       i.receipt_units, i.issue_units, i.adjustment_units, i.on_hand_units, i.implied_opening_units,
       CASE WHEN i.issue_units > 0 THEN i.receipt_units / i.issue_units END AS receipts_per_unit_issued,
       p.received_spend, p.po_lines, i.backorder_lines
FROM dim_stock_item i
JOIN dim_supplier s ON s.supplier_id = i.supplier_id
LEFT JOIN (SELECT stock_item_id, SUM(received_spend) AS received_spend, COUNT(*) AS po_lines
           FROM fact_purchase_lines GROUP BY stock_item_id) p ON p.stock_item_id = i.stock_item_id;
