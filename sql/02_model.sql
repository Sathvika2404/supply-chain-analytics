-- 02 · Warehouse model (star schema). Portable SQL (DuckDB and Snowflake).

CREATE OR REPLACE TABLE params AS
SELECT MAX(move_date) AS snapshot_date FROM stg_stock_moves;               -- 2016-05-31

-- ---------------------------------------------------------------- dimensions
CREATE OR REPLACE TABLE dim_date AS
SELECT calendar_date                                          AS date,
       YEAR(calendar_date) * 10000 + MONTH(calendar_date) * 100 + DAY(calendar_date) AS date_key,
       YEAR(calendar_date)                                    AS year,
       QUARTER(calendar_date)                                 AS quarter,
       MONTH(calendar_date)                                   AS month_number,
       CASE MONTH(calendar_date) WHEN 1 THEN 'Jan' WHEN 2 THEN 'Feb' WHEN 3 THEN 'Mar' WHEN 4 THEN 'Apr'
            WHEN 5 THEN 'May' WHEN 6 THEN 'Jun' WHEN 7 THEN 'Jul' WHEN 8 THEN 'Aug' WHEN 9 THEN 'Sep'
            WHEN 10 THEN 'Oct' WHEN 11 THEN 'Nov' ELSE 'Dec' END AS month_short,
       CAST(YEAR(calendar_date) AS VARCHAR) || '-' || LPAD(CAST(MONTH(calendar_date) AS VARCHAR), 2, '0') AS year_month,
       YEAR(calendar_date) * 100 + MONTH(calendar_date)       AS year_month_number,
       CAST(DATE_TRUNC('month', calendar_date) AS DATE)       AS month_start
FROM raw_calendar;

CREATE OR REPLACE TABLE dim_supplier AS
SELECT SupplierID AS supplier_id, SupplierName AS supplier_name, SupplierCategoryName AS supplier_category,
       PaymentDays AS payment_days, DeliveryMethodName AS delivery_method
FROM raw_suppliers;

CREATE OR REPLACE TABLE dim_customer AS
SELECT CustomerID AS customer_id, CustomerCategoryName AS customer_category,
       COALESCE(BuyingGroupName, 'Independent') AS buying_group,
       CityName AS city, StateProvinceName AS state_province, SalesTerritory AS sales_territory
FROM raw_customers;

-- Item ledger: receipts, issues and adjustments over the whole history, reconciled to on-hand at the snapshot.
CREATE OR REPLACE TABLE item_ledger AS
SELECT h.StockItemID                                                           AS stock_item_id,
       h.QuantityOnHand                                                        AS on_hand_units,
       COALESCE(SUM(CASE WHEN m.move_type = 'Receipt' THEN m.quantity END), 0) AS receipt_units,
       COALESCE(-SUM(CASE WHEN m.move_type = 'Issue' THEN m.quantity END), 0)  AS issue_units,
       COALESCE(SUM(CASE WHEN m.move_type = 'Stocktake adjustment' THEN m.quantity END), 0) AS adjustment_units,
       COALESCE(SUM(m.quantity), 0)                                            AS net_movement_units,
       h.QuantityOnHand - COALESCE(SUM(m.quantity), 0)                         AS implied_opening_units
FROM raw_stock_item_holdings h
LEFT JOIN stg_stock_moves m ON m.stock_item_id = h.StockItemID
GROUP BY h.StockItemID, h.QuantityOnHand;

CREATE OR REPLACE TABLE dim_stock_item AS
WITH demand AS (
    SELECT m.stock_item_id, -SUM(m.quantity) AS issue_units_365
    FROM stg_stock_moves m CROSS JOIN params p
    WHERE m.move_type = 'Issue' AND m.move_date > CAST(p.snapshot_date - INTERVAL '365 days' AS DATE)
    GROUP BY m.stock_item_id
), grp AS (
    SELECT StockItemID AS stock_item_id, MIN(StockGroupName) AS primary_stock_group, COUNT(*) AS stock_group_count
    FROM raw_stock_item_groups GROUP BY StockItemID
), bo AS (
    SELECT l.StockItemID AS stock_item_id, COUNT(*) AS backorder_lines
    FROM raw_order_lines l JOIN stg_orders o ON o.order_id = l.OrderID
    WHERE o.order_type = 'Backorder' GROUP BY l.StockItemID
), base AS (
    SELECT i.StockItemID AS stock_item_id, i.StockItemName AS stock_item_name, i.SupplierID AS supplier_id,
           COALESCE(i.ColorName, 'N/A') AS color, COALESCE(g.primary_stock_group, 'Unassigned') AS primary_stock_group,
           i.UnitPackage AS unit_package, i.OuterPackage AS outer_package, i.QuantityPerOuter AS quantity_per_outer,
           i.LeadTimeDays AS master_lead_days, i.IsChillerStock AS is_chiller_stock,
           i.UnitPrice AS unit_price, h.LastCostPrice AS unit_cost,
           h.ReorderLevel AS reorder_level, h.TargetStockLevel AS target_stock_level,
           lg.on_hand_units, lg.receipt_units, lg.issue_units, lg.adjustment_units, lg.implied_opening_units,
           CASE WHEN lg.implied_opening_units < 0 THEN 'Ledger exception' ELSE 'Reconciles' END AS ledger_status,
           COALESCE(d.issue_units_365, 0) AS issue_units_365,
           COALESCE(d.issue_units_365, 0) / 365.0 AS avg_daily_demand,
           COALESCE(b.backorder_lines, 0) AS backorder_lines
    FROM raw_stock_items i
    JOIN raw_stock_item_holdings h ON h.StockItemID = i.StockItemID
    JOIN item_ledger lg ON lg.stock_item_id = i.StockItemID
    LEFT JOIN demand d ON d.stock_item_id = i.StockItemID
    LEFT JOIN grp g    ON g.stock_item_id = i.StockItemID
    LEFT JOIN bo b     ON b.stock_item_id = i.StockItemID
)
SELECT base.*,
       on_hand_units * unit_cost                                                    AS inventory_value,
       CASE WHEN avg_daily_demand > 0 THEN on_hand_units / avg_daily_demand END      AS days_of_supply,
       GREATEST(on_hand_units - 365 * avg_daily_demand, 0)                          AS excess_units,
       GREATEST(on_hand_units - 365 * avg_daily_demand, 0) * unit_cost              AS excess_value,
       CASE WHEN unit_price > 0 THEN (unit_price - unit_cost) / unit_price END      AS gross_margin_pct,
       CASE WHEN ledger_status = 'Ledger exception' THEN '0 Ledger exception'
            WHEN avg_daily_demand = 0 THEN '6 No sales in last 365 days'
            WHEN on_hand_units / avg_daily_demand < 90 THEN '1 Under 90 days'
            WHEN on_hand_units / avg_daily_demand < 365 THEN '2 90 days to 1 year'
            WHEN on_hand_units / avg_daily_demand < 365 * 5 THEN '3 1 to 5 years'
            WHEN on_hand_units / avg_daily_demand < 365 * 20 THEN '4 5 to 20 years'
            ELSE '5 Over 20 years' END                                              AS stock_cover_band
FROM base;

-- ---------------------------------------------------------------- facts
-- Customer order = the original order; backorders (and backorders of backorders) roll up to it.
CREATE OR REPLACE TABLE order_root AS
WITH RECURSIVE chain (order_id, root_order_id, depth) AS (
    SELECT order_id, order_id, 0 FROM stg_orders WHERE parent_order_id IS NULL
    UNION ALL
    SELECT o.order_id, c.root_order_id, c.depth + 1
    FROM stg_orders o JOIN chain c ON o.parent_order_id = c.order_id
)
SELECT order_id, root_order_id, depth FROM chain;

CREATE OR REPLACE TABLE fact_order_lines AS
SELECT l.OrderLineID                     AS order_line_id,
       l.OrderID                         AS order_id,
       r.root_order_id                   AS customer_order_id,
       o.order_type,
       o.customer_id,
       l.StockItemID                     AS stock_item_id,
       o.order_date,
       o.expected_delivery_date,
       inv.delivered_date,
       l.Quantity                        AS quantity,
       l.UnitPrice                       AS unit_price,
       l.Quantity * l.UnitPrice          AS line_value,
       CASE WHEN o.order_type = 'Backorder' THEN 1 ELSE 0 END AS is_backorder_line,
       CASE WHEN inv.invoice_id IS NULL THEN 1 ELSE 0 END     AS is_open,
       CASE WHEN inv.delivered_date IS NULL THEN NULL
            WHEN inv.delivered_date <= o.expected_delivery_date THEN 1 ELSE 0 END AS is_on_time,
       CASE WHEN inv.delivered_date IS NOT NULL
            THEN GREATEST(DATEDIFF('day', o.expected_delivery_date, inv.delivered_date), 0) END AS days_late
FROM raw_order_lines l
JOIN stg_orders o  ON o.order_id = l.OrderID
JOIN order_root r  ON r.order_id = l.OrderID
LEFT JOIN stg_invoices inv ON inv.order_id = l.OrderID;

CREATE OR REPLACE TABLE fact_customer_orders AS
WITH agg AS (
    SELECT customer_order_id,
           COUNT(*)                                  AS lines,
           SUM(is_backorder_line)                    AS backordered_lines,
           SUM(line_value)                           AS order_value,
           MAX(CASE WHEN is_open = 1 THEN 1 ELSE 0 END) AS has_open_lines,
           MAX(delivered_date)                       AS last_delivered_date
    FROM fact_order_lines GROUP BY customer_order_id
)
SELECT o.order_id AS customer_order_id, o.customer_id, o.order_date, o.expected_delivery_date,
       inv.delivered_date                                         AS first_delivered_date,
       a.lines, a.backordered_lines, a.order_value,
       CASE WHEN a.backordered_lines > 0 THEN 1 ELSE 0 END        AS is_split,
       a.has_open_lines                                           AS is_open,
       CASE WHEN inv.delivered_date IS NULL THEN NULL
            WHEN inv.delivered_date <= o.expected_delivery_date THEN 1 ELSE 0 END AS is_first_delivery_on_time,
       -- OTIF: shipped complete in one delivery, on or before the expected date. A split order is never OTIF,
       -- even while its backorder is still open; an unshipped order counts as not OTIF once its date has passed.
       CASE WHEN a.backordered_lines > 0 THEN 0
            WHEN inv.delivered_date IS NULL AND o.expected_delivery_date >= (SELECT snapshot_date FROM params) THEN NULL
            WHEN inv.delivered_date <= o.expected_delivery_date THEN 1 ELSE 0 END AS is_otif,
       CASE WHEN a.has_open_lines = 0 THEN DATEDIFF('day', o.order_date, a.last_delivered_date) END AS days_to_complete
FROM stg_orders o
JOIN agg a ON a.customer_order_id = o.order_id
LEFT JOIN stg_invoices inv ON inv.order_id = o.order_id
WHERE o.parent_order_id IS NULL;

CREATE OR REPLACE TABLE fact_purchase_lines AS
SELECT p.*,
       DATEDIFF('day', order_date, expected_delivery_date)                      AS expected_lead_days,
       DATEDIFF('day', order_date, receipt_date)                                AS actual_lead_days,
       CASE WHEN receipt_date IS NULL THEN 1 ELSE 0 END                         AS is_open,
       CASE WHEN receipt_date IS NULL THEN NULL
            WHEN receipt_date <= expected_delivery_date THEN 1 ELSE 0 END       AS is_on_time,
       CASE WHEN received_outers < ordered_outers THEN 1 ELSE 0 END            AS is_short_received
FROM stg_purchase_lines p;

CREATE OR REPLACE TABLE fact_sales_lines AS
SELECT il.InvoiceLineID AS invoice_line_id, il.InvoiceID AS invoice_id, inv.invoice_date, inv.customer_id,
       il.StockItemID AS stock_item_id, il.Quantity AS quantity,
       il.Quantity * il.UnitPrice                      AS revenue,
       il.LineProfit                                   AS gross_profit,
       il.Quantity * il.UnitPrice - il.LineProfit      AS cogs
FROM raw_invoice_lines il
JOIN stg_invoices inv ON inv.invoice_id = il.InvoiceID;

-- Month-end stock per item. Closing stock can only be rebuilt where the ledger reconciles (it is NULL for the
-- 9 ledger-exception items). Valued at the current cost price (no historical cost is available).
CREATE OR REPLACE TABLE fact_inventory_monthly AS
WITH months AS (SELECT DISTINCT month_start FROM dim_date),
mv AS (
    SELECT stock_item_id, CAST(DATE_TRUNC('month', move_date) AS DATE) AS month_start,
           SUM(CASE WHEN move_type = 'Receipt' THEN quantity ELSE 0 END)              AS receipt_units,
           -SUM(CASE WHEN move_type = 'Issue' THEN quantity ELSE 0 END)               AS issue_units,
           SUM(CASE WHEN move_type = 'Stocktake adjustment' THEN quantity ELSE 0 END) AS adjustment_units,
           SUM(quantity)                                                              AS net_units
    FROM stg_stock_moves GROUP BY 1, 2
), grid AS (
    SELECT i.stock_item_id, m.month_start, i.implied_opening_units, i.unit_cost, i.ledger_status
    FROM dim_stock_item i CROSS JOIN months m
)
SELECT g.stock_item_id, g.month_start,
       COALESCE(mv.receipt_units, 0) AS receipt_units,
       COALESCE(mv.issue_units, 0) AS issue_units,
       COALESCE(mv.adjustment_units, 0) AS adjustment_units,
       CASE WHEN g.ledger_status = 'Reconciles' THEN
            g.implied_opening_units + SUM(COALESCE(mv.net_units, 0))
                OVER (PARTITION BY g.stock_item_id ORDER BY g.month_start ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW)
       END AS closing_units,
       CASE WHEN g.ledger_status = 'Reconciles' THEN
            (g.implied_opening_units + SUM(COALESCE(mv.net_units, 0))
                OVER (PARTITION BY g.stock_item_id ORDER BY g.month_start ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW))
            * g.unit_cost
       END AS closing_value
FROM grid g
LEFT JOIN mv ON mv.stock_item_id = g.stock_item_id AND mv.month_start = g.month_start;
