
import pandas as pd

# Load performance data
df = pd.read_csv("data/sample_performance.csv")

print("Rows before cleaning:", len(df))

# Convert score columns to numeric
df["score"] = pd.to_numeric(df["score"], errors="coerce")
df["max_score"] = pd.to_numeric(df["max_score"], errors="coerce")

# Correct scores greater than max_score
df["score"] = df[["score", "max_score"]].min(axis=1)

# Save cleaned data
df.to_csv("data/cleaned_performance.csv", index=False)

print("Rows after cleaning:", len(df))
print("Performance cleaning completed!")
print("Output saved: data/cleaned_performance.csv")
