# Do users return after their first visit?

The synthetic sample covers 22 September to 20 December 2026 in UTC.
Of 1,200 registrations, 1,062 had a recorded visit. Daily active users
averaged 90.43 on 7–13 December and 93.86 on 14–20 December. Returning
users accounted for 16 of the 24 additional active user-days. A growing
base can produce this pattern even with unchanged individual return rates.

## Run from the repository root

```powershell
Get-Content -Raw analytics/sql/retention.sql | docker compose exec -T db psql -U miniapp -d miniapp_analytics_demo -v ON_ERROR_STOP=1 -v start_date=2026-09-22 -v end_date=2026-12-20
```

Day 0 is the first recorded identified visit across all available history.
D7 counts a visit exactly seven UTC calendar days later. Multiple visits
on the same day count once. The Monday label groups first visits by week.
The first week begins before the report start and is partial.

- retention_pct uses everyone observable for the specified day.
- common_pct uses only users observable through day 30 for all three
  horizons. Use it to compare D1, D7 and D30 on a fixed population.
- A blank percentage means no eligible users. Zero means nobody returned
  among eligible users. ALL pools user counts before division.
- For comparisons across weeks, use complete weeks with all users eligible
  for the selected horizon. Keep the end date within observed coverage.

## Cross-checks for the default sample

The ALL rows should show 1,062 first visitors and eligible counts of
1,048 (D1), 974 (D7) and 701 (D30), derived independently from daily
new users. The common base should be 701 throughout. Both D30 percentages
must match. These checks apply only to the default synthetic sample.
