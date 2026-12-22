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
SQL metrics. Review identity and timestamp issues remain open.

Run the service-level unit tests in the configured Python environment:

```powershell
python -m unittest discover -s tests -p "test_*.py" -v
```
