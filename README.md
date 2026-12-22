# MiniApp Analytics

**[Open the interactive dashboard](https://goslightxd.github.io/miniapp-analytic/)**

**Does a growing daily audience mean users are more likely to return?**

This case study follows a Telegram app catalog from visit tracking in FastAPI
through PostgreSQL reports to a pandas notebook and an interactive dashboard.
It uses **synthetic data** generated with seed 42 over 90 days, from 22 September
to 20 December 2026 (UTC).

[Analysis notebook](analytics/notebooks/retention.ipynb) · [SQL reports](analytics/sql/) · [Dashboard instructions](analytics/dashboard/README.md)

## What changed in December?

Average daily active users grew **3.79%**, from 90.43 on 7–13 December to
93.86 on 14–20 December. Returning users accounted for 16 of the 24 extra
active user-days. A person active on three dates contributes three user-days.
As the user base grows, more people have an opportunity to return. To check
whether return rates improved, we need to compare cohorts at the same age.

![Daily audience split between returning and first-time users, with a seven-day mean](analytics/figures/audience.png)

Of 1,200 registered users, 1,062 opened at least one app during the observation
period (88.5%). They made 9,089 recorded visits across 60 apps. On 20 December,
94 users were active that day, 457 over the last seven days and 915 over the
last 30 days. Each window counts distinct identified users.

## Who came back?

Day 0 is the first recorded visit. Each row of the heatmap groups people by
the week of that visit. D7 counts a return exactly seven calendar days later.

| Return day | Returned / eligible | Exact-day rate | Rate among the same 701 users |
|---|---:|---:|---:|
| D1 | 425 / 1,048 | 40.55% | 40.37% |
| D7 | 171 / 974 | 17.56% | 17.12% |
| D30 | 33 / 701 | 4.71% | 4.71% |

The last column keeps only users with 30 days of follow-up. Grey cells have
no eligible users. An asterisk marks partial follow-up. For example, 67 of
86 users in the week of 16 November had reached D30 by the cutoff.

![Exact-day retention for 13 weekly first-visit cohorts](analytics/figures/retention.png)

**Interpretation.** The December cohorts had too little follow-up to evaluate
D30. Even among older cohorts, missing day 30 does not establish churn. A
useful follow-up is to compare exact D30 with any return on days 24–30 for
the same 701 users. This would capture occasional use.

The [generator](scripts/seed_analytics.py) explicitly makes returns less
likely with time. The results illustrate a measurement approach and cannot
establish real Telegram behavior or the impact of a product change.

## Explore locally

Open [index.html](analytics/dashboard/index.html) in a browser after downloading
the repository. The built dashboard works offline. Switch between 7, 30 and
90 days, inspect individual dates, or compare the two retention denominators.

To run the notebook in an activated Python 3.11+ environment, use the repository root.

```powershell
python -m pip install -r analytics/requirements.txt
python -m jupyterlab analytics/notebooks/retention.ipynb
```

The notebook reads [bundled CSV reports](analytics/sample/) by default.
For a database-backed run, follow the [PostgreSQL setup and SQL guide](analytics/README.md)
and set `LIVE = True` in the notebook. The dashboard reads its own snapshot.
After replacing both CSVs, rebuild it with `python analytics/dashboard/build.py`.

## How the numbers were checked

| Question | Implementation |
|---|---|
| Can we identify repeat visitors? | [Visit tracking](app/routers/visits.py) associates visits with authenticated users and suppresses repeat visits to the same app within ten minutes. |
| Are event dates and identifiers usable? | [Data quality](analytics/sql/data_quality.sql) checks coverage, timestamp order and rating bounds. |
| How many registrations led to activity? | [Overview](analytics/sql/overview.sql) checks for a visit after registration by the reporting cutoff. |
| How large is the active audience? | [Activity](analytics/sql/activity.sql) builds a calendar, counts rolling distinct users and separates first visits from returns. |
| Which categories attract visits? | [Categories](analytics/sql/categories.sql) aggregates visits and reviews separately to prevent double counting. |
| Who had enough follow-up? | [Retention](analytics/sql/retention.sql) computes eligible populations and pooled rates. The notebook cross-checks these against daily first visits. |
