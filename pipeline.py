"""D3: reusable cleaning, reconciliation and summary."""
import pandas as pd

RAW_FILE = "orders_raw.csv"


def clean(raw, stores):
    """Drop exact duplicates and test records, then take city and cluster from dark_stores."""
    orders = raw.drop_duplicates()
    orders = orders[orders["customer_id"] != "test_01"]
    return orders.drop(columns="city").merge(stores, on="store_id", how="left", validate="many_to_one")


def check(raw, clean_orders):
    """Print the reconciliation table."""
    duplicates = int(raw.duplicated().sum())
    tests = int((raw.drop_duplicates()["customer_id"] == "test_01").sum())
    status = clean_orders["status"].value_counts()
    table = pd.DataFrame(
        [("Raw rows", len(raw)), ("Exact duplicate rows removed", duplicates),
         ("Test records removed", tests), ("Clean rows", len(clean_orders)),
         ("Cancelled", status["cancelled"]), ("Delivered", status["delivered"])],
        columns=["step", "rows"])
    print(table.to_string(index=False))
    assert len(raw) - duplicates - tests == len(clean_orders)


def summarize(clean_orders):
    """Print overall compliance, compliance by city and the worst cluster."""
    delivered = clean_orders[clean_orders["status"] == "delivered"]
    on_time = delivered["delivery_minutes"] <= 10
    by_cluster = on_time.groupby(delivered["cluster"]).mean() * 100
    print(f"Overall compliance: {on_time.mean() * 100:.2f}%")
    for city, value in (on_time.groupby(delivered["city"]).mean() * 100).items():
        print(f"{city}: {value:.2f}%")
    print(f"Worst cluster: {by_cluster.idxmin()} ({by_cluster.min():.2f}%)")


if __name__ == "__main__":
    raw_orders = pd.read_csv(RAW_FILE)
    cleaned = clean(raw_orders, pd.read_csv("dark_stores.csv"))
    check(raw_orders, cleaned)
    summarize(cleaned)
