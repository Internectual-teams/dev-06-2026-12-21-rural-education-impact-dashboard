import pandas as pd
import logging
from pathlib import Path

# Set project paths
BASE_DIR = Path(__file__).resolve().parents[2]
DATA_DIR = BASE_DIR / "data"

# Set up logging
logging.basicConfig(
    level=logging.INFO,
    format="%(levelname)s: %(message)s"
)

def clean_enrollment():
    logging.info("Cleaning enrollment data")
    df = pd.read_csv(DATA_DIR / "sample_enrollment.csv")
    df = df.drop_duplicates(subset=["student_id"])
    df["grade"] = df["grade"].fillna("Unknown")
    df["enrollment_date"] = pd.to_datetime(
        df["enrollment_date"], errors="coerce"
    )
    return df

def clean_attendance():
    logging.info("Cleaning attendance data")
    df = pd.read_csv(DATA_DIR / "sample_attendance.csv")
    df = df.drop_duplicates()
    df["attendance_date"] = pd.to_datetime(
        df["attendance_date"], errors="coerce"
    )
    df["attended_hours"] = pd.to_numeric(
        df["attended_hours"], errors="coerce"
    ).fillna(0).clip(lower=0)
    return df

def clean_performance():
    logging.info("Cleaning performance data")
    df = pd.read_csv(DATA_DIR / "sample_performance.csv")
    df = df.drop_duplicates()
    df["score"] = pd.to_numeric(df["score"], errors="coerce")
    df["max_score"] = pd.to_numeric(df["max_score"], errors="coerce")
    df["score"] = df["score"].clip(lower=0)
    df["score"] = df[["score", "max_score"]].min(axis=1)
    return df

def aggregate_metrics(enrollment, attendance, performance):
    logging.info("Aggregating school metrics")

    attendance_metrics = attendance.groupby("school_id")[
        "attended_hours"
    ].mean()

    performance["passed"] = (
        performance["score"] > performance["max_score"] * 0.5
    )
    pass_metrics = performance.groupby("school_id")["passed"].mean() * 100

    enrollment_metrics = enrollment.groupby("school_id")[
        "student_id"
    ].nunique()

    metrics = pd.concat(
        [attendance_metrics, pass_metrics, enrollment_metrics],
        axis=1
    )

    metrics.columns = [
        "avg_attendance_hours",
        "pass_rate",
        "enrollment_count"
    ]

    final_scores = performance[
        performance["exam_name"].str.lower() == "final"
    ].groupby("school_id")["score"].mean()

    metrics["avg_final_score"] = final_scores
    return metrics.reset_index()

def run_pipeline():
    enrollment = clean_enrollment()
    attendance = clean_attendance()
    performance = clean_performance()

    metrics = aggregate_metrics(
        enrollment, attendance, performance
    )

    output_file = DATA_DIR / "aggregated_metrics.csv"
    metrics.to_csv(output_file, index=False)

    logging.info("Pipeline completed successfully")
    logging.info("Output saved to %s", output_file)

if __name__ == "__main__":
    run_pipeline()
