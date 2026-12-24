-- a04 · Inventory health: stock cover bands (days of supply on last-365-day demand) and excess stock.
CREATE OR REPLACE TABLE a04_inventory_health AS
SELECT stock_cover_band,
       COUNT(*)                         AS items,
       SUM(on_hand_units)               AS on_hand_units,
       SUM(inventory_value)             AS inventory_value,
       SUM(excess_value)                AS excess_value,
       MEDIAN(days_of_supply)           AS median_days_of_supply,
       SUM(issue_units_365 * unit_cost) AS cost_of_issues_365
FROM dim_stock_item
GROUP BY stock_cover_band;
