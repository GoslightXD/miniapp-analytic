-- Usage: psql -v start_date=2026-09-22 -v end_date=2026-12-20 -f overview.sql
BEGIN TRANSACTION READ ONLY;
SET LOCAL TIME ZONE 'UTC';

WITH params AS (
    SELECT :'start_date'::date AS start_date, :'end_date'::date AS end_date
),
period_visits AS (
    SELECT v.*
    FROM visits v CROSS JOIN params p
    WHERE v.ts >= p.start_date::timestamptz
      AND v.ts < (p.end_date + 1)::timestamptz
),
registered_users AS (
    SELECT u.id, u.created_at
    FROM users u CROSS JOIN params p
    WHERE u.created_at >= p.start_date::timestamptz
      AND u.created_at < (p.end_date + 1)::timestamptz
),
activation AS (
    SELECT u.id, EXISTS (
        SELECT 1
        FROM period_visits v
        WHERE v.user_id = u.id AND v.ts >= u.created_at
    ) AS activated
    FROM registered_users u
),
visit_totals AS (
    SELECT COUNT(*) AS recorded_visits,
           COUNT(user_id) AS identified_visits,
           COUNT(DISTINCT user_id) AS active_users
    FROM period_visits
),
registration_totals AS (
    SELECT COUNT(*) AS registrations,
           COUNT(*) FILTER (WHERE activated) AS activated_users
    FROM activation
)
SELECT r.registrations,
       r.activated_users,
       r.registrations - r.activated_users AS not_activated,
       ROUND(100.0 * r.activated_users / NULLIF(r.registrations, 0), 2) AS activation_rate_pct,
       v.recorded_visits,
       v.identified_visits,
       v.active_users,
       ROUND(v.identified_visits::numeric / NULLIF(v.active_users, 0), 2) AS visits_per_active_user
FROM registration_totals r CROSS JOIN visit_totals v;

-- Navigation source distribution; unknown is retained in the denominator.
WITH params AS (
    SELECT :'start_date'::date AS start_date, :'end_date'::date AS end_date
),
source_counts AS (
    SELECT COALESCE(NULLIF(BTRIM(v.source), ''), 'unknown') AS source,
           COUNT(*) AS recorded_visits,
           COUNT(DISTINCT v.user_id) AS active_users
    FROM visits v CROSS JOIN params p
    WHERE v.ts >= p.start_date::timestamptz
      AND v.ts < (p.end_date + 1)::timestamptz
    GROUP BY 1
)
SELECT source, recorded_visits, active_users,
       ROUND(100.0 * recorded_visits / NULLIF(SUM(recorded_visits) OVER (), 0), 2) AS visit_share_pct
FROM source_counts
ORDER BY recorded_visits DESC, source;

ROLLBACK;
