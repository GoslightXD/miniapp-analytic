# MiniApp analytics dashboard

Open index.html locally in a browser. The report uses the bundled synthetic
UTC data and makes no network requests. Rebuild after refreshing both CSVs
with the same observation period using Python from the repository root:

```powershell
python analytics/dashboard/build.py
```

The range changes the activity plot and visit count. Audience cards use the
last observed date, including previous days outside the selected range for
WAU and MAU. The cohort tab always uses the full observation period.
The common population includes only users with 30 days of follow-up.
A blank rate means no eligible users. The first week's window starts on
22 September even though the Monday label is 21 September.

The data generator makes returns less likely as time passes. Observed
differences illustrate the method and do not establish causal effects.
