-- a05 · Supplier scorecard: spend, share, on-time, lead time (actual vs promised vs item master), fill rate.
CREATE OR REPLACE TABLE a05_supplier_scorecard AS
SELECT s.supplier_id, s.supplier_name, s.supplier_category,
       COUNT(DISTINCT p.po_id)                                   AS purchase_orders,
       COUNT(*)                                                  AS po_lines,
       COUNT(DISTINCT p.stock_item_id)                           AS items_bought,
       SUM(p.ordered_spend)                                      AS ordered_spend,
       SUM(p.ordered_spend) / SUM(SUM(p.ordered_spend)) OVER ()  AS spend_share,
       AVG(CAST(p.is_on_time AS DOUBLE))                         AS on_time_rate,
       AVG(p.actual_lead_days)                                   AS avg_actual_lead_days,
       AVG(p.expected_lead_days)                                 AS avg_promised_lead_days,
       AVG(p.master_lead_days)                                   AS avg_master_lead_days,
       SUM(p.received_outers) * 1.0 / SUM(p.ordered_outers)      AS unit_fill_rate,
       SUM(p.is_short_received)                                  AS short_received_lines,
       SUM(p.is_open)                                            AS open_lines,
       SUM(CASE WHEN i.ledger_status = 'Ledger exception' THEN p.ordered_spend ELSE 0 END) AS spend_on_exception_items
FROM fact_purchase_lines p
JOIN dim_supplier s   ON s.supplier_id = p.supplier_id
JOIN dim_stock_item i ON i.stock_item_id = p.stock_item_id
GROUP BY s.supplier_id, s.supplier_name, s.supplier_category;
