-- a02 · Which items cause backorders? Pareto of backordered lines by item.
CREATE OR REPLACE TABLE a02_backorder_by_item AS
WITH b AS (
    SELECT stock_item_id, COUNT(*) AS backorder_lines, SUM(quantity) AS backorder_units,
           SUM(line_value) AS backorder_value, SUM(is_open) AS open_backorder_lines
    FROM fact_order_lines WHERE is_backorder_line = 1 GROUP BY stock_item_id
)
SELECT b.stock_item_id, i.stock_item_name, i.ledger_status, b.backorder_lines, b.backorder_units,
       b.backorder_value, b.open_backorder_lines,
       b.backorder_lines * 1.0 / SUM(b.backorder_lines) OVER ()                       AS share_of_backorder_lines,
       SUM(b.backorder_lines) OVER (ORDER BY b.backorder_lines DESC, b.stock_item_id
                                    ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW) * 1.0
           / SUM(b.backorder_lines) OVER ()                                           AS cumulative_share,
       ROW_NUMBER() OVER (ORDER BY b.backorder_lines DESC, b.stock_item_id)           AS item_rank
FROM b JOIN dim_stock_item i ON i.stock_item_id = b.stock_item_id;
