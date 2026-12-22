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

## Known limitations from the source code

- The current visit endpoint inserts visits without a user ID, preventing
  reliable DAU, WAU, MAU and user-level retention calculations.
- The current 10-minute suppression applies per app across all users,
  meaning recorded visits may undercount true activity.
- Reviews use an anonymous author key rather than a user foreign key;
  a user-level visit-to-review funnel cannot be inferred reliably.
- The review timestamp is defined as a string in the migration.

The next stage is to repair instrumentation and generate a separately
labelled, reproducible synthetic dataset for portfolio analysis. Do not
invent user IDs for historical unidentified visits.
