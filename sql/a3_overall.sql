-- Question: what share of delivered orders arrived within 10 minutes?
SELECT COUNT(*) AS delivered,
       SUM(delivery_minutes <= 10) AS on_time,
       ROUND(100.0 * SUM(delivery_minutes <= 10) / COUNT(*), 2) AS compliance_pct
FROM orders_clean
WHERE status = 'delivered';
