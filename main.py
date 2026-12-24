"""DA-038-W3-02: Clean Raw Attendance and Performance Data"""

import pandas as pd

df = pd.read_csv("data.csv", parse_dates=["date"])
df["revenue"] = df["units"] * df["unit_price"]

print(df.head())
print()
print(df.groupby("region")["revenue"].sum().sort_values(ascending=False))
