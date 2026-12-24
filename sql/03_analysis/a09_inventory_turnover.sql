-- a09 · Inventory turnover by year for items whose ledger reconciles (218 of 227).
-- Turnover = cost of goods sold ÷ average month-end inventory value. 2016 covers Jan–May only.
CREATE OR REPLACE TABLE a09_inventory_turnover AS
WITH inv AS (
    SELECT YEAR(month_start) AS year, month_start, SUM(closing_value) AS closing_value
    FROM fact_inventory_monthly f
    JOIN dim_stock_item i ON i.stock_item_id = f.stock_item_id
    WHERE i.ledger_status = 'Reconciles'
    GROUP BY 1, 2
), cogs AS (
    SELECT YEAR(s.invoice_date) AS year, SUM(s.cogs) AS cogs, SUM(s.revenue) AS revenue
    FROM fact_sales_lines s JOIN dim_stock_item i ON i.stock_item_id = s.stock_item_id
    WHERE i.ledger_status = 'Reconciles'
    GROUP BY 1
)
SELECT inv.year, COUNT(*) AS months, AVG(inv.closing_value) AS avg_inventory_value, c.cogs, c.revenue,
       c.cogs / AVG(inv.closing_value) AS turnover,
       c.cogs / AVG(inv.closing_value) * 12.0 / COUNT(*) AS annualised_turnover,
       365.0 / (c.cogs / AVG(inv.closing_value) * 12.0 / COUNT(*)) AS days_inventory_outstanding
FROM inv JOIN cogs c ON c.year = inv.year
GROUP BY inv.year, c.cogs, c.revenue;
