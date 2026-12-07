SELECT region,
       count(*) AS eligible_orders,
       sum(delay > 0) AS late_orders,
       round(100.0 * avg(delay > 0), 2) AS late_pct,
       round(avg(CASE WHEN delay > 0 THEN delay END), 2) AS mean_days_late
FROM dispatch
GROUP BY region
HAVING count(*) >= 100
ORDER BY eligible_orders DESC;
