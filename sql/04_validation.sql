-- 04 · Validation. 'error' checks must return 0 failures; 'warn' checks measure documented data characteristics.
CREATE OR REPLACE TABLE validation_results AS
SELECT 'every raw order line is in fact_order_lines exactly once' AS check_name, 'error' AS severity,
       ABS((SELECT COUNT(*) FROM raw_order_lines) - (SELECT COUNT(DISTINCT order_line_id) FROM fact_order_lines))
     + ABS((SELECT COUNT(*) FROM fact_order_lines) - (SELECT COUNT(DISTINCT order_line_id) FROM fact_order_lines)) AS failures
UNION ALL SELECT 'every order resolves to a root customer order', 'error',
       (SELECT COUNT(*) FROM stg_orders) - (SELECT COUNT(*) FROM order_root)
UNION ALL SELECT 'customer orders = orders that are not backorders', 'error',
       ABS((SELECT COUNT(*) FROM fact_customer_orders) - (SELECT COUNT(*) FROM stg_orders WHERE parent_order_id IS NULL))
UNION ALL SELECT 'order value in fact_order_lines = raw quantity x price (to the cent)', 'error',
       CASE WHEN ABS((SELECT SUM(line_value) FROM fact_order_lines)
                   - (SELECT SUM(Quantity * UnitPrice) FROM raw_order_lines)) < 0.01 THEN 0 ELSE 1 END
UNION ALL SELECT 'customer order value sums to order-line value', 'error',
       CASE WHEN ABS((SELECT SUM(order_value) FROM fact_customer_orders)
                   - (SELECT SUM(line_value) FROM fact_order_lines)) < 0.01 THEN 0 ELSE 1 END
UNION ALL SELECT 'at most one invoice per order', 'error',
       (SELECT COUNT(*) - COUNT(DISTINCT order_id) FROM stg_invoices)
UNION ALL SELECT 'every PO line in fact_purchase_lines', 'error',
       ABS((SELECT COUNT(*) FROM raw_purchase_order_lines) - (SELECT COUNT(*) FROM fact_purchase_lines))
UNION ALL SELECT 'PO spend = ordered outers x price (to the cent)', 'error',
       CASE WHEN ABS((SELECT SUM(ordered_spend) FROM fact_purchase_lines)
                   - (SELECT SUM(OrderedOuters * ExpectedUnitPricePerOuter) FROM raw_purchase_order_lines)) < 0.01 THEN 0 ELSE 1 END
UNION ALL SELECT 'every stock movement in item_ledger', 'error',
       CASE WHEN (SELECT SUM(net_movement_units) FROM item_ledger) = (SELECT SUM(quantity) FROM stg_stock_moves) THEN 0 ELSE 1 END
UNION ALL SELECT 'stock issues = invoiced quantity (each invoice line issues stock once)', 'error',
       CASE WHEN (SELECT -SUM(quantity) FROM stg_stock_moves WHERE move_type = 'Issue')
               = (SELECT SUM(quantity) FROM fact_sales_lines) THEN 0 ELSE 1 END
UNION ALL SELECT 'reconciling items: rebuilt May-2016 closing stock = on-hand', 'error',
       (SELECT COUNT(*) FROM fact_inventory_monthly f JOIN dim_stock_item i ON i.stock_item_id = f.stock_item_id
        WHERE i.ledger_status = 'Reconciles' AND f.month_start = DATE '2016-05-01' AND f.closing_units <> i.on_hand_units)
UNION ALL SELECT 'reconciling items: rebuilt stock never negative', 'error',
       (SELECT COUNT(*) FROM fact_inventory_monthly WHERE closing_units < 0)
UNION ALL SELECT 'every fact key in its dimension', 'error',
       (SELECT COUNT(*) FROM fact_order_lines f LEFT JOIN dim_stock_item d ON d.stock_item_id = f.stock_item_id WHERE d.stock_item_id IS NULL)
     + (SELECT COUNT(*) FROM fact_order_lines f LEFT JOIN dim_customer d ON d.customer_id = f.customer_id WHERE d.customer_id IS NULL)
     + (SELECT COUNT(*) FROM fact_purchase_lines f LEFT JOIN dim_supplier d ON d.supplier_id = f.supplier_id WHERE d.supplier_id IS NULL)
     + (SELECT COUNT(*) FROM fact_order_lines f LEFT JOIN dim_date d ON d.date = f.order_date WHERE d.date IS NULL)
     + (SELECT COUNT(*) FROM fact_purchase_lines f LEFT JOIN dim_date d ON d.date = f.order_date WHERE d.date IS NULL)
UNION ALL SELECT 'a02 backorder shares sum to 100%', 'error',
       CASE WHEN ABS((SELECT SUM(share_of_backorder_lines) FROM a02_backorder_by_item) - 1) < 1e-9 THEN 0 ELSE 1 END
UNION ALL SELECT 'a04 band items sum to all items', 'error',
       (SELECT COUNT(*) FROM dim_stock_item) - (SELECT SUM(items) FROM a04_inventory_health)
-- documented characteristics (warn)
UNION ALL SELECT 'DQ items whose stock ledger does not reconcile to on-hand (implied opening stock < 0)', 'warn',
       (SELECT COUNT(*) FROM dim_stock_item WHERE ledger_status = 'Ledger exception')
UNION ALL SELECT 'DQ orders never invoiced (open at snapshot)', 'warn',
       (SELECT COUNT(*) FROM stg_orders o LEFT JOIN stg_invoices i ON i.order_id = o.order_id WHERE i.invoice_id IS NULL)
UNION ALL SELECT 'DQ PO lines received short (received < ordered)', 'warn',
       (SELECT COUNT(*) FROM fact_purchase_lines WHERE is_short_received = 1)
UNION ALL SELECT 'DQ PO lines never received', 'warn',
       (SELECT COUNT(*) FROM fact_purchase_lines WHERE is_open = 1)
UNION ALL SELECT 'DQ PO lines received after the promised date', 'warn',
       (SELECT COUNT(*) FROM fact_purchase_lines WHERE is_on_time = 0)
UNION ALL SELECT 'DQ items with item-master lead time above every observed receipt', 'warn',
       (SELECT COUNT(*) FROM (SELECT stock_item_id, MAX(master_lead_days) m, MAX(actual_lead_days) a
                              FROM fact_purchase_lines GROUP BY stock_item_id) x WHERE m > a)
UNION ALL SELECT 'DQ items at or below reorder level', 'warn',
       (SELECT COUNT(*) FROM dim_stock_item WHERE on_hand_units <= reorder_level);
