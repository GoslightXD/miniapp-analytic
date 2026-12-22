-- Daily active users and rolling 7/30-day distinct users in UTC.
-- Usage: psql -v start_date=2026-09-22 -v end_date=2026-12-20 -f activity.sql
BEGIN TRANSACTION READ ONLY;
SET LOCAL TIME ZONE 'UTC';

WITH params AS (
    SELECT :'start_date'::date AS start_date, :'end_date'::date AS end_date
),
calendar AS (
    SELECT g::date AS report_date
    FROM params p
    CROSS JOIN LATERAL generate_series(p.start_date::timestamp, p.end_date::timestamp, INTERVAL '1 day') AS g
),
daily_users AS (
    SELECT DISTINCT v.ts::date AS activity_date, v.user_id
    FROM visits v CROSS JOIN params p
    WHERE v.user_id IS NOT NULL
      AND v.ts >= (p.start_date - 29)::timestamptz
      AND v.ts < (p.end_date + 1)::timestamptz
),
first_activity AS (
    SELECT v.user_id, MIN(v.ts)::date AS first_active_date
    FROM visits v CROSS JOIN params p
    WHERE v.user_id IS NOT NULL
      AND v.ts < (p.end_date + 1)::timestamptz
    GROUP BY v.user_id
),
new_users AS (
    SELECT first_active_date AS report_date, COUNT(*) AS new_active_users
    FROM first_activity
    GROUP BY first_active_date
),
daily_visits AS (
    SELECT v.ts::date AS report_date, COUNT(*) AS recorded_visits
    FROM visits v CROSS JOIN params p
    WHERE v.ts >= p.start_date::timestamptz
      AND v.ts < (p.end_date + 1)::timestamptz
    GROUP BY 1
),
rolling_activity AS (
    SELECT c.report_date,
           COUNT(DISTINCT d.user_id) FILTER (WHERE d.activity_date = c.report_date) AS dau,
           COUNT(DISTINCT d.user_id) FILTER (WHERE d.activity_date >= c.report_date - 6) AS wau,
           COUNT(DISTINCT d.user_id) AS mau
    FROM calendar c
    LEFT JOIN daily_users d
        ON d.activity_date BETWEEN c.report_date - 29 AND c.report_date
    GROUP BY c.report_date
)
SELECT a.report_date,
       COALESCE(v.recorded_visits, 0) AS recorded_visits,
       a.dau, a.wau, a.mau,
       COALESCE(n.new_active_users, 0) AS new_active_users,
       a.dau - COALESCE(n.new_active_users, 0) AS returning_active_users,
       ROUND(100.0 * a.dau / NULLIF(a.mau, 0), 2) AS dau_mau_pct,
       ROUND(AVG(a.dau) OVER (ORDER BY a.report_date ROWS BETWEEN 6 PRECEDING AND CURRENT ROW), 2)
           AS dau_7d_avg
FROM rolling_activity a
LEFT JOIN daily_visits v USING (report_date)
LEFT JOIN new_users n USING (report_date)
ORDER BY a.report_date;

ROLLBACK;
