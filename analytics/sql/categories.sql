-- Category demand and review quality, aggregated separately to avoid join fan-out.
-- Usage: psql -v start_date=2026-09-22 -v end_date=2026-12-20 -f categories.sql
BEGIN TRANSACTION READ ONLY;
SET LOCAL TIME ZONE 'UTC';

WITH params AS (
    SELECT :'start_date'::date AS start_date, :'end_date'::date AS end_date
),
catalog AS (
    SELECT a.id, COALESCE(NULLIF(BTRIM(a.category), ''), 'Uncategorized') AS category
    FROM apps a CROSS JOIN params p
    WHERE a.created_at < (p.end_date + 1)::timestamptz
),
category_apps AS (
    SELECT category, COUNT(*) AS app_count FROM catalog GROUP BY category
),
category_visits AS (
    SELECT a.category, COUNT(*) AS recorded_visits,
           COUNT(DISTINCT v.user_id) AS active_users,
           COUNT(DISTINCT v.app_id) AS visited_apps
    FROM visits v JOIN catalog a ON a.id = v.app_id CROSS JOIN params p
    WHERE v.ts >= p.start_date::timestamptz
      AND v.ts < (p.end_date + 1)::timestamptz
    GROUP BY a.category
),
category_reviews AS (
    SELECT a.category, COUNT(*) AS review_count, AVG(r.rating) AS average_rating
    FROM reviews r JOIN catalog a ON a.id = r.app_id CROSS JOIN params p
    WHERE r.created_at >= p.start_date::timestamptz
      AND r.created_at < (p.end_date + 1)::timestamptz
    GROUP BY a.category
),
combined AS (
    SELECT a.category, a.app_count,
           COALESCE(v.recorded_visits, 0) AS recorded_visits,
           COALESCE(v.active_users, 0) AS active_users,
           COALESCE(v.visited_apps, 0) AS visited_apps,
           COALESCE(r.review_count, 0) AS review_count,
           ROUND(r.average_rating::numeric, 2) AS average_rating
    FROM category_apps a
    LEFT JOIN category_visits v USING (category)
    LEFT JOIN category_reviews r USING (category)
)
SELECT category, app_count, recorded_visits, active_users, visited_apps, review_count,
       average_rating,
       ROUND(100.0 * recorded_visits / NULLIF(SUM(recorded_visits) OVER (), 0), 2) AS visit_share_pct,
       ROUND(recorded_visits::numeric / NULLIF(app_count, 0), 2) AS visits_per_catalog_app
FROM combined
ORDER BY recorded_visits DESC, category;

ROLLBACK;
