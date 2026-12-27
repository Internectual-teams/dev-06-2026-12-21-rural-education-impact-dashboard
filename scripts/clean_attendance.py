
import pandas as pd

# Load attendance data
df = pd.read_csv("data/sample_attendance.csv")

print("Rows before cleaning:", len(df))

# Fill missing attended hours
df["attended_hours"] = df["attended_hours"].fillna(0)

# Convert attendance date
df["attendance_date"] = pd.to_datetime(
    df["attendance_date"],
    errors="coerce"
)

# Remove negative attended hours
df["attended_hours"] = df["attended_hours"].clip(lower=0)

# Save cleaned data
df.to_csv("data/cleaned_attendance.csv", index=False)

print("Rows after cleaning:", len(df))
print("Attendance cleaning completed!")
