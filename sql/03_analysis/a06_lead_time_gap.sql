-- a06 · Lead-time gap: item-master lead time vs promised (PO expected date) vs actual receipt.
CREATE OR REPLACE TABLE a06_lead_time_gap AS
SELECT master_lead_days,
       COUNT(*)                                               AS po_lines,
       COUNT(DISTINCT stock_item_id)                          AS items,
       AVG(expected_lead_days)                                AS avg_promised_lead_days,
       AVG(actual_lead_days)                                  AS avg_actual_lead_days,
       MAX(actual_lead_days)                                  AS max_actual_lead_days,
       AVG(master_lead_days - actual_lead_days)               AS avg_overstatement_days
FROM fact_purchase_lines
WHERE receipt_date IS NOT NULL
GROUP BY master_lead_days;
