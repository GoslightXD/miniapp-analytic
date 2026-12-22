"""Build the offline report using only the Python standard library."""
import csv
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent


def read(name):
    with (HERE.parent / "sample" / f"{name}.csv").open(encoding="utf-8-sig", newline="") as src:
        return [{k: (v if k in {"report_date", "cohort_monday"} else float(v) if v else None)
                 for k, v in row.items()} for row in csv.DictReader(src)]


def main():
    daily = sorted(read("activity"), key=lambda r: r["report_date"])
    retention = read("retention")
    if not daily or not all(r["dau"] == r["new_active_users"] + r["returning_active_users"]
                            and r["dau"] <= r["wau"] <= r["mau"] for r in daily):
        raise ValueError("Check daily user counts")
    for day in (1, 7, 30):
        rows = [r for r in retention if r["day_n"] == day]
        total, = [r for r in rows if r["cohort_monday"] == "ALL"]
        for key in ("eligible_users", "retained_users", "cohort_size", "common_base"):
            if sum(r[key] for r in rows if r["cohort_monday"] != "ALL") != total[key]:
                raise ValueError(f"Inconsistent D{day} totals for {key}")
    payload = json.dumps([daily, retention], separators=(",", ":"), allow_nan=False)
    template = (HERE / "template.html").read_text(encoding="utf-8")
    (HERE / "index.html").write_text(template.replace("__REPORT__", payload.replace("<", "\\u003c")), encoding="utf-8")
    print(f"Built dashboard for {len(daily)} days and {len(retention) - 3} cohort cells.")


if __name__ == "__main__":
    main()
