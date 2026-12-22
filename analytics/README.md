# MiniApp Analytics

## Business objective

Understand how users interact with the catalog, which categories are in
demand and whether users return. First, establish whether the recorded
data can support those questions.

## Stage 1: Data quality

Run from the root of the repository after starting PostgreSQL and
applying the Alembic migrations:

```powershell
Get-Content -Raw analytics/sql/data_quality.sql | docker compose exec -T db psql -U miniapp -d miniapp -v ON_ERROR_STOP=1
```

The audit is read-only and returns aggregated results, not personal data.

| Check | Interpretation |
|---|---|
| Table volumes | Indicates whether data is available. Empty tables are not evidence of healthy metrics. |
| Identification rate | Share of recorded visits linked to a known user. A NULL rate means no recorded visits. |
| Visit source | Missing source limits acquisition-channel analysis. |
| Activity by date | Counts recorded visits and known users in UTC; excludes unidentified users from unique-user counts. |
| Timestamp checks | Records before creation or in the future require investigation. A day differing from UTC may indicate a time-zone mismatch. |
| Categories and ratings | Missing categories and invalid review ratings can affect reports. |
| Column types | Verify temporal field types against the applied database schema. |

## Baseline limitations before instrumentation repair

- The original visit endpoint inserts visits without a user ID, preventing
  reliable DAU, WAU, MAU and user-level retention calculations.
- The original 10-minute suppression applies per app across all users,
  meaning recorded visits may undercount true activity.
- Reviews use an anonymous author key rather than a user foreign key;
  a user-level visit-to-review funnel cannot be inferred reliably.
- The review timestamp is defined as a string in the migration.

Do not invent user IDs for historical unidentified visits.

## Stage 2: Visit instrumentation

The POST /apps/{app_id}/visit endpoint now requires an authenticated user.
Pass the Telegram JWT as Authorization: Bearer <token>. The optional
source query parameter describes the navigation origin: catalog, search,
leaderboard, direct or unknown. Unknown is used when the client supplies
no source; it is not an acquisition channel.

An event is recorded at most once in a rolling ten-minute window for
the same user and application. The timestamp and day are stored in UTC.
The user-row lock serializes concurrent registrations for a user in
PostgreSQL. Counts therefore represent deduplicated recorded visits,
not every click. Anonymous legacy rows are kept unchanged.

This is a breaking change for clients that call the endpoint without
authentication. The Telegram authentication router is now registered.

The next stage is a separately labelled synthetic dataset, followed by
SQL metrics. Review identity remains open.

Run the service-level unit tests in the configured Python environment:

```powershell
python -m unittest discover -s tests -p "test_*.py" -v
```

## Stage 3: Synthetic dataset

This dataset is simulated, not real Telegram traffic. It uses six categories,
60 fictional apps, 1,200 registered users and 90 days ending 2026-12-20
by default. The fixed random seed makes the data reproducible. Different
engagement levels, repeat activity, category preference and navigation
sources are simulated assumptions, not business findings.

Review timestamps have been migrated to PostgreSQL timestamptz.
The original anonymous author model remains unchanged.

Create a separate database named miniapp_analytics_demo to avoid mixing
synthetic records with other data:

```powershell
docker compose exec db createdb -U miniapp miniapp_analytics_demo
$env:DATABASE_URL = "postgresql+asyncpg://miniapp:miniapp@localhost:5432/miniapp_analytics_demo"
python -m alembic upgrade head
python -m scripts.seed_analytics --preview
python -m scripts.seed_analytics
Get-Content -Raw analytics/sql/data_quality.sql | docker compose exec -T db psql -U miniapp -d miniapp_analytics_demo -v ON_ERROR_STOP=1
Remove-Item Env:DATABASE_URL
```

The seeder refuses other database names and non-empty application tables.
A failed insertion is rolled back. It does not truncate or delete records.
Use the demo database for subsequent analytics.

```powershell
python -m unittest discover -s tests -p "test_*.py" -v
```

## Stage 4: Product metrics

Run the SQL reports for an explicit inclusive UTC date range:

```powershell
Get-Content -Raw analytics/sql/overview.sql | docker compose exec -T db psql -U miniapp -d miniapp_analytics_demo -v ON_ERROR_STOP=1 -v start_date=2026-09-22 -v end_date=2026-12-20
Get-Content -Raw analytics/sql/activity.sql | docker compose exec -T db psql -U miniapp -d miniapp_analytics_demo -v ON_ERROR_STOP=1 -v start_date=2026-09-22 -v end_date=2026-12-20
Get-Content -Raw analytics/sql/categories.sql | docker compose exec -T db psql -U miniapp -d miniapp_analytics_demo -v ON_ERROR_STOP=1 -v start_date=2026-09-22 -v end_date=2026-12-20
```

| Metric | Definition |
|---|---|
| DAU | Distinct identified users with at least one recorded visit on the UTC date. |
| WAU | Distinct identified users with a visit in the trailing 7 days, including the report date. |
| MAU | Distinct identified users with a visit in the trailing 30 days, including the report date. |
| DAU/MAU | Daily active users divided by trailing 30-day active users. |
| New active users | Users whose first-ever recorded activity falls on the report date. |
| Returning active users | DAU minus new active users. |
| Activation rate | Share of users registered in the selected range with a visit by the range end. Not a fixed-horizon conversion metric. |
| Visit share | Recorded visits for a navigation source or category divided by the total visits. |

The date spine preserves days with zero activity. Rolling distinct user
counts must not be calculated by summing DAU. The early rolling windows
use all available recorded history; they may be incomplete on real data
when earlier history is missing. The 7-day DAU average uses up to seven
report dates, so its early values may have fewer observations.

Category reports use separate visit and review aggregates to avoid a
many-to-many join multiplying counts. Unique users can overlap across
categories; category-level distinct users are not additive. Average
rating is NULL for categories with no reviews. Review counts are not
a user-level conversion funnel.

All results come from a synthetic dataset. Findings demonstrate the
analysis process, not actual market behavior.
