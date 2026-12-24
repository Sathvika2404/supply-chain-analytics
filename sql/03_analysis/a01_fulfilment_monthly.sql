-- a01 · Customer-order fulfilment by order month: in-full, on-time, OTIF, backorders, time to complete.
CREATE OR REPLACE TABLE a01_fulfilment_monthly AS
SELECT CAST(DATE_TRUNC('month', order_date) AS DATE)            AS month,
       COUNT(*)                                                 AS customer_orders,
       SUM(is_split)                                            AS split_orders,
       1 - AVG(CAST(is_split AS DOUBLE))                        AS in_full_rate,
       AVG(CAST(is_first_delivery_on_time AS DOUBLE))           AS first_delivery_on_time_rate,
       AVG(CAST(is_otif AS DOUBLE))                             AS otif_rate,
       SUM(lines)                                               AS lines,
       SUM(backordered_lines)                                   AS backordered_lines,
       SUM(is_open)                                             AS open_orders,
       AVG(CASE WHEN is_split = 1 THEN days_to_complete END)    AS avg_days_to_complete_split,
       SUM(order_value)                                         AS order_value
FROM fact_customer_orders
GROUP BY 1;
