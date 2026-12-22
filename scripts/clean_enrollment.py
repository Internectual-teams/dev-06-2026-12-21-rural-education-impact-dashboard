import pandas as pd

# Read the enrollment dataset
df = pd.read_csv("data/sample_enrollment.csv")

print("Rows before cleaning:", len(df))

# Check missing values
print("\nMissing values:")
print(df.isna().sum())

# Fill missing grade values
df["grade"] = df["grade"].fillna("Unknown")

# Convert enrollment dates
df["enrollment_date"] = pd.to_datetime(
    df["enrollment_date"],
    errors="coerce"
)

# Sort by date to keep the earliest enrollment
df = df.sort_values(
    by="enrollment_date",
    na_position="last"
)

# Remove duplicate student IDs
df = df.drop_duplicates(
    subset="student_id",
    keep="first"
)

# Save cleaned dataset
df.to_csv("data/cleaned_enrollment.csv", index=False)

print("\nRows after cleaning:", len(df))
print("Enrollment data cleaning completed!")
