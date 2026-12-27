
import pandas as pd
from pathlib import Path

# Project folder
BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"

# Read cleaned datasets
enrollment = pd.read_csv(DATA_DIR / "cleaned_enrollment.csv")
attendance = pd.read_csv(DATA_DIR / "cleaned_attendance.csv")
performance = pd.read_csv(DATA_DIR / "cleaned_performance.csv")

# Calculate average attendance hours per school
attendance_metrics = attendance.groupby("school_id")["attended_hours"].mean()

# Calculate pass rate per school
performance["passed"] = performance["score"] > (performance["max_score"] * 0.5)
pass_metrics = performance.groupby("school_id")["passed"].mean() * 100

# Calculate enrollment count per school
enrollment_metrics = enrollment.groupby("school_id")["student_id"].nunique()

# Combine all metrics
metrics = pd.concat(
    [attendance_metrics, pass_metrics, enrollment_metrics],
    axis=1
)

metrics.columns = [
    "avg_attendance_hours",
    "pass_rate",
    "enrollment_count"
]

# Calculate average Final exam score per school
final_scores = performance[
    performance["exam_name"].str.lower() == "final"
].groupby("school_id")["score"].mean()

metrics["avg_final_score"] = final_scores

# Save aggregated metrics
output_file = DATA_DIR / "aggregated_metrics.csv"
metrics.to_csv(output_file, index=True)

print("Aggregation completed successfully!")
print(metrics)
print(f"Output saved to: {output_file}")
