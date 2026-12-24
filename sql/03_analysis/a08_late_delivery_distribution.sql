-- a08 · How late are late deliveries? Delivered orders by days late and order type.
CREATE OR REPLACE TABLE a08_late_delivery_distribution AS
WITH o AS (
    SELECT order_id, order_type, MAX(days_late) AS days_late
    FROM fact_order_lines WHERE delivered_date IS NOT NULL GROUP BY order_id, order_type
)
SELECT order_type,
       CASE WHEN days_late = 0 THEN '0 On time'
            WHEN days_late <= 7 THEN '1 1-7 days'
            WHEN days_late <= 30 THEN '2 8-30 days'
            WHEN days_late <= 90 THEN '3 31-90 days'
            ELSE '4 Over 90 days' END AS lateness_band,
       COUNT(*) AS delivered_orders,
       MEDIAN(days_late) AS median_days_late
FROM o GROUP BY 1, 2;
