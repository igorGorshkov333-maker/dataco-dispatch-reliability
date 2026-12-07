SELECT mode,
       COUNT(*) AS eligible_orders,
       SUM(delay > 0) AS late_orders,
       ROUND(100.0 * AVG(delay > 0), 2) AS late_pct,
       ROUND(AVG(CASE WHEN delay > 0 THEN delay END), 2) AS mean_days_late
FROM dispatch
GROUP BY mode
ORDER BY late_orders DESC;
