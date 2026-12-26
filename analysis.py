"""Evidence for A2 to E3. Run clean.py first."""
import sqlite3
from pathlib import Path

import pandas as pd

orders = pd.read_csv("orders_clean.csv", parse_dates=["order_ts"])
con = sqlite3.connect("qc.db")
pd.read_csv("orders_clean.csv").to_sql("orders_clean", con, if_exists="replace", index=False)

d = orders[orders["status"] == "delivered"].copy()
d["late"] = d["delivery_minutes"] > 10
d["week"] = (d["order_ts"] - pd.Timestamp("2026-11-02")).dt.days // 7 + 1
d["day_part"] = pd.cut(d["order_ts"].dt.hour, [6, 10, 14, 18, 21, 23],
                       labels=["Morning", "Midday", "Afternoon", "Evening", "Night"]).astype(str)
d["period"] = d["day_part"].where(d["day_part"] == "Evening", "Other hours")
overall_late = d["late"].mean()


def section(name):
    print(f"\n=== {name} ===")


def show(table):
    print(table.to_string(index=False))


def segments(keys, data=d):
    t = data.groupby(keys)["late"].agg(orders="size", late_orders="sum").reset_index()
    t["compliance_pct"] = (100 * (1 - t["late_orders"] / t["orders"])).round(2)
    t["excess_late"] = (t["late_orders"] - t["orders"] * overall_late).round(1)
    return t


def interval(label, segment, comparison):
    a, b = segment["delivery_minutes"], comparison["delivery_minutes"]
    gap = a.mean() - b.mean()
    se = (a.var() / len(a) + b.var() / len(b)) ** 0.5
    low, high = gap - 1.96 * se, gap + 1.96 * se
    return {"comparison": label, "n1": len(a), "n2": len(b), "gap_min": round(gap, 3), "se": round(se, 3),
            "ci_low": round(low, 3), "ci_high": round(high, 3),
            "includes_zero": "yes" if low <= 0 <= high else "no"}


section("A2")
print(f"Compliance with <= 10: {100 * (d['delivery_minutes'] <= 10).mean():.2f}%")
print(f"Compliance with <  10: {100 * (d['delivery_minutes'] < 10).mean():.2f}%")
print(f"Delivered orders at exactly 10.0 minutes: {(d['delivery_minutes'] == 10).sum()}")

section("A3")
for name in ["a3_overall", "a3_by_city", "a3_by_week"]:
    print(f"-- sql/{name}.sql")
    show(pd.read_sql(Path(f"sql/{name}.sql").read_text(), con))
pandas_city = (100 * (1 - d.groupby("city")["late"].mean())).round(2)
sql_city = pd.read_sql(Path("sql/a3_by_city.sql").read_text(), con).set_index("city")["compliance_pct"]
print(f"pandas overall: {100 * (1 - overall_late):.2f}")
print("pandas by city:", pandas_city.to_dict())
sql_overall = pd.read_sql(Path("sql/a3_overall.sql").read_text(), con)["compliance_pct"][0]
assert abs(sql_overall - 100 * (1 - overall_late)) < 0.05
assert (sql_city - pandas_city).abs().max() < 0.05
print("SQL and pandas agree within 0.05 points: yes")

for task, name in [("B1", "b1_day_part"), ("B2", "b2_cluster_rank")]:
    section(task)
    show(pd.read_sql(Path(f"sql/{name}.sql").read_text(), con))

section("B3")
show(segments("category"))
weak = d[d["category"].isin(segments("category").nsmallest(2, "compliance_pct")["category"])]
for split in ["city", "period"]:
    print(f"\nCompliance % by category and {split}")
    print((100 * (1 - d.pivot_table(index="category", columns=split, values="late"))).round(2)
          .loc[weak["category"].unique()].to_string())
print("\nTwo weakest categories by city and period")
show(segments(["category", "city", "period"], weak))

section("B4")
print(f"Overall late rate: {100 * overall_late:.2f}%")
for keys in ["day_part", "cluster", ["city", "category"]]:
    print()
    show(segments(keys).sort_values("excess_late", ascending=False))
print(f"\nLate orders: {d['late'].sum()}; allowed at 90%: {int(0.1 * len(d))}; "
      f"to remove: {d['late'].sum() - int(0.1 * len(d))}")
context = d.assign(whitefield=d["cluster"].eq("Whitefield").map({True: "Whitefield", False: "Other clusters"}))
print("\nMean distance (km)")
print(context.groupby("whitefield")["distance_km"].mean().round(2).to_string())

section("B5")
mumbai = d[d["city"] == "Mumbai"]
ice = d[d["category"] == "Ice Cream & Frozen"]
grocery = d[d["category"] == "Grocery & Staples"]
show(pd.DataFrame([
    interval("Evening vs other day-parts", d[d["day_part"] == "Evening"], d[d["day_part"] != "Evening"]),
    interval("Whitefield vs other clusters", d[d["cluster"] == "Whitefield"], d[d["cluster"] != "Whitefield"]),
    interval("Mumbai F&V vs other Mumbai categories",
             mumbai[mumbai["category"] == "Fruits & Vegetables"],
             mumbai[mumbai["category"] != "Fruits & Vegetables"]),
    interval("Ice Cream vs Grocery, all hours", ice, grocery),
    interval("Ice Cream vs Grocery, outside Evening",
             ice[ice["period"] != "Evening"], grocery[grocery["period"] != "Evening"]),
]))

section("C")
for keys in [["city", "week"], ["city", "day_part"], ["city", "category"]]:
    print(segments(keys).pivot(index=keys[1], columns="city", values="compliance_pct").to_string(), "\n")
show(segments(["city", "cluster"]).sort_values("excess_late", ascending=False))

section("D2")
raw = pd.read_csv("orders_raw.csv")
print("1. raw rows:", len(raw), "| distinct clean orders:", orders["order_id"].nunique(),
      "| delivered:", len(d), "| dates:", orders["order_ts"].min().date(), "to", orders["order_ts"].max().date())
print("2. raw rows spelled exactly 'Mumbai' and delivered:",
      len(raw[(raw["city"] == "Mumbai") & (raw["status"] == "delivered")]),
      "| clean Mumbai delivered:", (d["city"] == "Mumbai").sum())
print("3. columns:", list(raw.columns))
print(f"4. mean minutes: {d['delivery_minutes'].mean():.2f} | late orders: {d['late'].sum()} "
      f"({100 * overall_late:.2f}%)")
print("5. raw minimum:", raw["delivery_minutes"].min(),
      "| from test_01:", raw.loc[raw["delivery_minutes"] == raw["delivery_minutes"].min(), "customer_id"].unique(),
      "| clean minimum:", d["delivery_minutes"].min())
weekly = 100 * (1 - d.groupby("week")["late"].mean())
print(f"6. week 1: {weekly[1]:.2f} | week 4: {weekly[4]:.2f} | drop in points: {weekly[1] - weekly[4]:.2f}")
print("7. columns mentioning riders:", [c for c in raw.columns if "rider" in c])
by_week = (100 * (1 - d.pivot_table(index="cluster", columns="week", values="late"))).round(2)
by_week["change_w1_w4"] = (by_week[4] - by_week[1]).round(2)
print("8. compliance % by cluster and week")
print(by_week.to_string())

section("E3")
trend = []
for week, group in d.groupby("week"):
    evening = group["period"] == "Evening"
    trend.append({"week": week, "evening_share_pct": round(100 * evening.mean(), 2),
                  "evening_compliance": round(100 * (1 - group.loc[evening, "late"].mean()), 2),
                  "other_compliance": round(100 * (1 - group.loc[~evening, "late"].mean()), 2),
                  "overall": round(100 * (1 - group["late"].mean()), 2)})
show(pd.DataFrame(trend))
first, last = d[d["week"] == 1], d[d["week"] == 4]


def parts(group):
    evening = group["period"] == "Evening"
    return evening.mean(), 1 - group.loc[evening, "late"].mean(), 1 - group.loc[~evening, "late"].mean()


s1, e1, o1 = parts(first)
s4, e4, o4 = parts(last)
total = 100 * ((s4 * e4 + (1 - s4) * o4) - (s1 * e1 + (1 - s1) * o1))
share = 100 * (s4 - s1) * (e1 - o1)
evening_rate = 100 * s4 * (e4 - e1)
other_rate = 100 * (1 - s4) * (o4 - o1)
print(f"Change week 1 to 4: {total:.2f} points = Evening share {share:.2f} "
      f"+ Evening compliance {evening_rate:.2f} + other-hours compliance {other_rate:.2f}")
con.close()
