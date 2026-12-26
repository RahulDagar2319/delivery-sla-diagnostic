"""A1: clean the raw orders, print the reconciliation and write orders_clean.csv."""
import pandas as pd

from pipeline import RAW_FILE, check, clean

raw_orders = pd.read_csv(RAW_FILE)
cleaned = clean(raw_orders, pd.read_csv("dark_stores.csv"))
check(raw_orders, cleaned)
cleaned.to_csv("orders_clean.csv", index=False)
