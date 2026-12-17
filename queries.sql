USE blinkit_ops;

-- A3
SELECT COUNT(*) AS clusters_rows    FROM clusters;
SELECT COUNT(*) AS dark_stores_rows FROM dark_stores;
SELECT COUNT(*) AS categories_rows  FROM categories;
SELECT COUNT(*) AS orders_rows      FROM orders;
SELECT SUM(delivery_minutes) AS total_delivery_minutes,
       SUM(order_value_inr)  AS total_order_value_inr
FROM orders;

-- A4a
SELECT COUNT(*) AS orders_with_missing_store
FROM orders o
LEFT JOIN dark_stores d ON o.store_id = d.store_id
WHERE d.store_id IS NULL;

-- A4b
SELECT d.store_id, d.store_name, COUNT(o.order_id) AS order_count
FROM dark_stores d
LEFT JOIN orders o ON o.store_id = d.store_id
GROUP BY d.store_id, d.store_name
ORDER BY order_count ASC;

-- A4c
SELECT d.store_id, d.store_name, COUNT(*) AS order_count
FROM dark_stores d
LEFT JOIN orders o ON o.store_id = d.store_id
GROUP BY d.store_id, d.store_name
ORDER BY order_count ASC;

-- A5
START TRANSACTION;

SELECT COUNT(*) AS store16_week8_orders
FROM orders
WHERE store_id = 16 AND order_week = 8;

DELETE FROM orders
WHERE store_id = 16 AND order_week = 8;

SELECT COUNT(*) AS total_orders_after_delete FROM orders;

ROLLBACK;

SELECT COUNT(*) AS total_orders_after_rollback FROM orders;

-- C1
SELECT c.city, COUNT(*) AS orders,
       ROUND(100.0 * SUM(o.within_10_min) / COUNT(*), 1) AS compliance_pct,
       ROUND(AVG(o.delivery_minutes), 2) AS avg_delivery_minutes
FROM orders o
JOIN dark_stores d ON o.store_id = d.store_id
JOIN clusters c ON d.cluster_id = c.cluster_id
GROUP BY c.city;

-- C2
SELECT o.order_hour, COUNT(*) AS orders,
       ROUND(100.0 * SUM(o.within_10_min) / COUNT(*), 1) AS compliance_pct,
       ROUND(AVG(o.delivery_minutes), 2) AS avg_delivery_minutes
FROM orders o
GROUP BY o.order_hour
ORDER BY o.order_hour;

-- C3
SELECT c.cluster_name, c.city, COUNT(*) AS orders,
       ROUND(100.0 * SUM(o.within_10_min) / COUNT(*), 1) AS compliance_pct,
       ROUND(AVG(o.delivery_minutes), 2) AS avg_delivery_minutes
FROM orders o
JOIN dark_stores d ON o.store_id = d.store_id
JOIN clusters c ON d.cluster_id = c.cluster_id
GROUP BY c.cluster_name, c.city
ORDER BY compliance_pct ASC;

-- C4
SELECT cat.category_name, COUNT(*) AS orders,
       ROUND(100.0 * SUM(o.within_10_min) / COUNT(*), 1) AS compliance_pct,
       ROUND(AVG(o.delivery_minutes), 2) AS avg_delivery_minutes
FROM orders o
JOIN categories cat ON o.category_id = cat.category_id
GROUP BY cat.category_name
ORDER BY compliance_pct ASC;

-- C5
WITH cell AS (
    SELECT c.cluster_name, o.day_part, COUNT(*) AS orders,
           ROUND(100.0 * SUM(o.within_10_min) / COUNT(*), 1) AS compliance_pct
    FROM orders o
    JOIN dark_stores d ON o.store_id = d.store_id
    JOIN clusters c ON d.cluster_id = c.cluster_id
    GROUP BY c.cluster_name, o.day_part
    HAVING COUNT(*) >= 100
),
ranked AS (
    SELECT cluster_name, day_part, orders, compliance_pct,
           RANK() OVER (ORDER BY compliance_pct ASC) AS rnk
    FROM cell
)
SELECT cluster_name, day_part, orders, compliance_pct, rnk
FROM ranked
WHERE rnk <= 3
ORDER BY rnk;

-- C6
WITH cluster_stats AS (
    SELECT c.city, c.cluster_name, COUNT(*) AS orders,
           ROUND(100.0 * SUM(o.within_10_min) / COUNT(*), 1) AS compliance_pct
    FROM orders o
    JOIN dark_stores d ON o.store_id = d.store_id
    JOIN clusters c ON d.cluster_id = c.cluster_id
    GROUP BY c.city, c.cluster_name
),
ranked AS (
    SELECT city, cluster_name, orders, compliance_pct,
           RANK() OVER (PARTITION BY city ORDER BY compliance_pct ASC) AS rnk
    FROM cluster_stats
)
SELECT city, cluster_name, orders, compliance_pct
FROM ranked
WHERE rnk = 1;

-- C7
WITH store_stats AS (
    SELECT d.store_id, d.store_name, COUNT(*) AS orders,
           ROUND(100.0 * SUM(o.within_10_min) / COUNT(*), 1) AS compliance_pct
    FROM orders o
    JOIN dark_stores d ON o.store_id = d.store_id
    GROUP BY d.store_id, d.store_name
)
SELECT store_id, store_name, orders, compliance_pct
FROM store_stats
WHERE compliance_pct < (SELECT 100.0 * SUM(within_10_min) / COUNT(*) FROM orders) - 20;

-- C8
SELECT c.city, o.order_week, COUNT(*) AS orders,
       ROUND(100.0 * SUM(o.within_10_min) / COUNT(*), 1) AS compliance_pct
FROM orders o
JOIN dark_stores d ON o.store_id = d.store_id
JOIN clusters c ON d.cluster_id = c.cluster_id
GROUP BY c.city, o.order_week
ORDER BY c.city, o.order_week;

-- C9
SELECT c.cluster_name, o.day_part, COUNT(*) AS late_orders,
       SUM(o.order_value_inr) AS late_order_value_inr
FROM orders o
JOIN dark_stores d ON o.store_id = d.store_id
JOIN clusters c ON d.cluster_id = c.cluster_id
WHERE o.delivery_minutes > 10
GROUP BY c.cluster_name, o.day_part
ORDER BY late_orders DESC
LIMIT 3;

-- C9b
SELECT COUNT(*) AS total_late_orders FROM orders WHERE delivery_minutes > 10;

-- C10a
SELECT COUNT(*) AS total_rows,
       COUNT(DISTINCT order_id) AS d_order_id,
       COUNT(DISTINCT store_id) AS d_store_id,
       COUNT(DISTINCT category_id) AS d_category_id,
       COUNT(DISTINCT order_hour) AS d_order_hour,
       COUNT(DISTINCT day_part) AS d_day_part
FROM orders;

-- C10b

CREATE INDEX idx_orders_store_hour ON orders (store_id, order_hour);
**Note:** The `CREATE INDEX` statement was executed once to create the composite index. If the query file is run again, skip this statement if the index already exists to avoid a duplicate-index error.
SHOW INDEX FROM orders;


-- C10c
SELECT * FROM orders WHERE store_id = 5;
SELECT * FROM orders WHERE store_id = 5 AND order_hour = 19;
SELECT * FROM orders WHERE order_hour = 19;

-- D1-H2
SELECT CASE WHEN cat.category_name = 'Fresh Produce'
            THEN 'Fresh Produce'
            ELSE 'All other categories' END AS grp,
       COUNT(*) AS orders,
       ROUND(100.0 * SUM(o.within_10_min) / COUNT(*), 1) AS compliance_pct
FROM orders o
JOIN dark_stores d ON o.store_id = d.store_id
JOIN clusters c ON d.cluster_id = c.cluster_id
JOIN categories cat ON o.category_id = cat.category_id
WHERE NOT (c.cluster_name = 'Koramangala-HSR' AND o.day_part = 'Afternoon')
GROUP BY grp;

-- D3-B
SELECT COUNT(*) AS orders,
       ROUND(100.0 * SUM(o.within_10_min) / COUNT(*), 1) AS compliance_pct
FROM orders o
JOIN dark_stores d ON o.store_id = d.store_id
JOIN clusters c ON d.cluster_id = c.cluster_id
WHERE NOT (
      (c.cluster_name = 'Andheri-Bandra West' AND o.day_part = 'Evening')
   OR (c.cluster_name = 'Whitefield-Marathahalli' AND o.day_part = 'Morning')
   OR (c.cluster_name = 'Koramangala-HSR' AND o.day_part = 'Afternoon')
);
