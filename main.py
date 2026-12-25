"""DA-038-W3-04: Integrate Data Pipeline and Finalize Aggregation"""

import pandas as pd

df = pd.read_csv("data.csv", parse_dates=["date"])
df["revenue"] = df["units"] * df["unit_price"]

print(df.head())
print()
print(df.groupby("region")["revenue"].sum().sort_values(ascending=False))
