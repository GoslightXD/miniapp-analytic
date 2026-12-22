-- Exact-day retention from first identified visit. Dates are inclusive in UTC.
-- end_date must be the last fully observed day or earlier.
BEGIN TRANSACTION READ ONLY;
SET LOCAL TIME ZONE 'UTC';

WITH params AS (
    SELECT :'start_date'::date AS lo, :'end_date'::date AS hi
),
activity AS (
    SELECT DISTINCT v.user_id, v.ts::date AS active_day
    FROM visits v CROSS JOIN params p
    WHERE v.user_id IS NOT NULL AND v.ts < (p.hi + 1)::timestamptz
),
first_visits AS (
    SELECT user_id, MIN(active_day) AS first_day
    FROM activity
    GROUP BY user_id
),
observations AS (
    SELECT f.user_id, date_trunc('week', f.first_day::timestamp)::date AS cohort_week,
           h.day_n, f.first_day + h.day_n <= p.hi AS eligible,
           f.first_day + 30 <= p.hi AS mature_30d,
           a.user_id IS NOT NULL AS returned
    FROM first_visits f
    CROSS JOIN params p
    CROSS JOIN (VALUES (1), (7), (30)) AS h(day_n)
    LEFT JOIN activity a ON a.user_id = f.user_id
                        AND a.active_day = f.first_day + h.day_n
    WHERE f.first_day BETWEEN p.lo AND p.hi
),
counts AS (
    SELECT cohort_week, day_n, COUNT(*) AS cohort_size,
           COUNT(*) FILTER (WHERE eligible) AS eligible_users,
           COUNT(*) FILTER (WHERE eligible AND returned) AS retained_users,
           COUNT(*) FILTER (WHERE mature_30d) AS common_base,
           COUNT(*) FILTER (WHERE mature_30d AND returned) AS common_retained
    FROM observations
    GROUP BY GROUPING SETS ((day_n), (cohort_week, day_n))
)
SELECT COALESCE(cohort_week::text, 'ALL') AS cohort_monday,
       day_n, cohort_size, eligible_users, retained_users,
       ROUND(100.0 * retained_users / NULLIF(eligible_users, 0), 2) AS retention_pct,
       common_base,
       ROUND(100.0 * common_retained / NULLIF(common_base, 0), 2) AS common_pct
FROM counts
ORDER BY cohort_week NULLS FIRST, day_n;

ROLLBACK;
