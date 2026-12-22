-- Audit recorded data before calculating product metrics.
-- The queries are read-only and use UTC for day boundaries.
BEGIN TRANSACTION READ ONLY;
SET LOCAL TIME ZONE 'UTC';

-- 1. Table volumes: check whether there is enough data for analysis.
SELECT 'users' AS table_name, COUNT(*) AS row_count FROM users
UNION ALL
SELECT 'apps', COUNT(*) FROM apps
UNION ALL
SELECT 'visits', COUNT(*) FROM visits
UNION ALL
SELECT 'reviews', COUNT(*) FROM reviews;

-- 2. Visit identification and source coverage.
SELECT
    COUNT(*) AS recorded_visits,
    COUNT(user_id) AS identified_visits,
    COUNT(*) FILTER (WHERE user_id IS NULL) AS unidentified_visits,
    COUNT(DISTINCT user_id) AS identified_users,
    ROUND(100.0 * COUNT(user_id) / NULLIF(COUNT(*), 0), 2)
        AS identification_rate_pct,
    COUNT(*) FILTER (WHERE NULLIF(BTRIM(source), '') IS NULL OR source = 'unknown')
        AS missing_sources
FROM visits;

-- 3. Coverage over time. Do not treat unidentified users as zero activity.
SELECT
    (ts AT TIME ZONE 'UTC')::date AS visit_date,
    COUNT(*) AS recorded_visits,
    COUNT(user_id) AS identified_visits,
    COUNT(DISTINCT user_id) AS identified_active_users,
    ROUND(100.0 * COUNT(user_id) / NULLIF(COUNT(*), 0), 2)
        AS identification_rate_pct
FROM visits
GROUP BY 1
ORDER BY 1;

-- 4. Visits that precede registration or catalog entry.
-- These may indicate a data-generation or timestamp issue.
SELECT
    COUNT(*) FILTER (WHERE v.ts < u.created_at) AS before_registration,
    COUNT(*) FILTER (WHERE v.ts < a.created_at) AS before_app_creation,
    COUNT(*) FILTER (WHERE v.ts > CURRENT_TIMESTAMP) AS future_visits,
    COUNT(*) FILTER (WHERE v.day <> (v.ts AT TIME ZONE 'UTC')::date)
        AS day_differs_from_utc
FROM visits v
LEFT JOIN users u ON v.user_id = u.id
JOIN apps a ON v.app_id = a.id;

-- 5. Category completeness and review rating validity.
SELECT
    COUNT(*) AS total_apps,
    COUNT(*) FILTER (WHERE NULLIF(BTRIM(category), '') IS NULL)
        AS missing_categories
FROM apps;

SELECT
    COUNT(*) AS total_reviews,
    COUNT(*) FILTER (WHERE rating NOT BETWEEN 1 AND 5)
        AS out_of_range_ratings
FROM reviews;

-- 6. Confirm actual column types before calculating temporal metrics.
SELECT table_name, column_name, data_type, is_nullable
FROM information_schema.columns
WHERE table_schema = 'public'
  AND ((table_name = 'visits' AND column_name IN ('ts', 'day', 'user_id'))
       OR (table_name = 'reviews' AND column_name = 'created_at'))
ORDER BY table_name, column_name;

ROLLBACK;
