"""Data loading and exploratory analysis for cleaned enrollment and attendance data."""

from pathlib import Path
from typing import Dict, Iterable, Tuple

import pandas as pd

ENROLLMENT_REQUIRED_COLUMNS = (
    "student_id",
    "school_id",
    "enrollment_date",
    "grade",
    "gender",
    "category",
)

ATTENDANCE_REQUIRED_COLUMNS = (
    "student_id",
    "school_id",
    "attendance_date",
    "attended_hours",
)

DEFAULT_EXPECTED_DAILY_HOURS = 8.0


def _validate_columns(
    df: pd.DataFrame,
    required_columns: Iterable[str],
    dataset_name: str,
) -> None:
    """Ensure required columns exist in a loaded DataFrame."""
    missing = [col for col in required_columns if col not in df.columns]
    if missing:
        missing_str = ", ".join(missing)
        raise ValueError(
            f"{dataset_name} is missing required column(s): {missing_str}"
        )


def load_csv(
    path: Path,
    required_columns: Iterable[str],
    dataset_name: str,
) -> pd.DataFrame:
    """Load a CSV file and verify its expected schema."""
    csv_path = Path(path)
    if not csv_path.exists():
        raise FileNotFoundError(
            f"{dataset_name} file not found: {csv_path}. "
            "Ensure the Data Analytics Pipeline has produced it or pass a custom path."
        )

    df = pd.read_csv(csv_path)
    _validate_columns(df, required_columns, dataset_name)
    return df


def load_cleaned_data(
    enrollment_path: Path,
    attendance_path: Path,
) -> Tuple[pd.DataFrame, pd.DataFrame]:
    """Read and parse cleaned enrollment and attendance CSV files."""
    enrollment_df = load_csv(
        enrollment_path,
        ENROLLMENT_REQUIRED_COLUMNS,
        "Cleaned enrollment CSV",
    )
    attendance_df = load_csv(
        attendance_path,
        ATTENDANCE_REQUIRED_COLUMNS,
        "Cleaned attendance CSV",
    )

    enrollment_df = enrollment_df.copy()
    enrollment_df["enrollment_date"] = pd.to_datetime(
        enrollment_df["enrollment_date"],
        errors="coerce",
    )

    attendance_df = attendance_df.copy()
    attendance_df["attendance_date"] = pd.to_datetime(
        attendance_df["attendance_date"],
        errors="coerce",
    )
    attendance_df["attended_hours"] = pd.to_numeric(
        attendance_df["attended_hours"],
        errors="coerce",
    )

    return enrollment_df, attendance_df


def _breakdown_table(
    df: pd.DataFrame,
    column: str,
    numeric_sort: bool = False,
) -> pd.DataFrame:
    """Return value counts and percentages for a categorical column."""
    if df.empty:
        return pd.DataFrame(columns=[column, "count", "percentage"])

    series = df[column].fillna("Unknown").astype(str).str.strip()
    series = series.replace("", "Unknown")

    counts = series.value_counts(dropna=False).reset_index()
    counts.columns = [column, "count"]
    total = int(counts["count"].sum())
    counts["percentage"] = (counts["count"] / total * 100.0).round(2) if total else 0.0

    if numeric_sort:
        sort_key = pd.to_numeric(counts[column], errors="coerce")
        counts = counts.assign(_num=sort_key, _str=counts[column].astype(str))
        counts = counts.sort_values(
            by=["_num", "_str"],
            na_position="last",
        ).drop(columns=["_num", "_str"])
    else:
        counts = counts.sort_values(
            by=["count", column],
            ascending=[False, True],
        )

    return counts.reset_index(drop=True)


def _normalize_id(series: pd.Series) -> pd.Series:
    """Trim whitespace from identifier strings and convert blanks to NA."""
    cleaned = series.astype("string").str.strip()
    return cleaned.mask(cleaned == "", pd.NA)


def filter_valid_attendance(attendance_df: pd.DataFrame) -> pd.DataFrame:
    """Return attendance rows with valid school_id, date, and non-negative hours."""
    _validate_columns(attendance_df, ATTENDANCE_REQUIRED_COLUMNS, "Attendance data")
    if attendance_df.empty:
        return attendance_df.copy()

    df = attendance_df.copy()
    df["school_id"] = _normalize_id(df["school_id"])
    df["student_id"] = _normalize_id(df["student_id"])
    df["attendance_date"] = pd.to_datetime(df["attendance_date"], errors="coerce")
    df["attended_hours"] = pd.to_numeric(df["attended_hours"], errors="coerce")
    df = df.dropna(subset=["school_id", "attendance_date", "attended_hours"])
    df = df[df["attended_hours"] >= 0]
    df["school_id"] = df["school_id"].astype(str)
    return df


def compute_enrollment_stats(enrollment_df: pd.DataFrame) -> Dict[str, object]:
    """Calculate total enrollments and counts by grade, gender, and category."""
    _validate_columns(enrollment_df, ENROLLMENT_REQUIRED_COLUMNS, "Enrollment data")

    total_enrollments = int(len(enrollment_df))
    normalized_students = _normalize_id(enrollment_df["student_id"]) if total_enrollments else pd.Series(dtype="string")
    normalized_schools = _normalize_id(enrollment_df["school_id"]) if total_enrollments else pd.Series(dtype="string")
    unique_students = int(normalized_students.dropna().nunique())
    non_null_students = normalized_students.dropna()
    duplicate_rows = int(non_null_students.duplicated().sum()) if not non_null_students.empty else 0
    school_count = int(normalized_schools.dropna().nunique())

    return {
        "total_enrollments": total_enrollments,
        "unique_students": unique_students,
        "duplicate_student_rows": duplicate_rows,
        "school_count": school_count,
        "by_grade": _breakdown_table(enrollment_df, "grade", numeric_sort=True),
        "by_gender": _breakdown_table(enrollment_df, "gender"),
        "by_category": _breakdown_table(enrollment_df, "category"),
    }


def compute_monthly_attendance(
    attendance_df: pd.DataFrame,
    expected_daily_hours: float = DEFAULT_EXPECTED_DAILY_HOURS,
) -> pd.DataFrame:
    """Compute average monthly attendance rate and hours per school.

    Because cleaned_attendance.csv provides attended_hours without an expected
    hours column, attendance rate is calculated as:
        clip(attended_hours / expected_daily_hours, 0, 1) * 100
    """
    _validate_columns(attendance_df, ATTENDANCE_REQUIRED_COLUMNS, "Attendance data")
    if expected_daily_hours <= 0:
        raise ValueError("expected_daily_hours must be greater than 0.")

    columns = [
        "school_id",
        "year_month",
        "avg_attended_hours",
        "avg_attendance_rate",
        "record_count",
    ]
    df = filter_valid_attendance(attendance_df)
    if df.empty:
        return pd.DataFrame(columns=columns)

    df["year_month"] = df["attendance_date"].dt.strftime("%Y-%m")
    df["attendance_rate"] = (
        (df["attended_hours"] / float(expected_daily_hours)).clip(lower=0.0, upper=1.0)
        * 100.0
    )

    monthly = (
        df.groupby(["school_id", "year_month"], as_index=False)
        .agg(
            avg_attended_hours=("attended_hours", "mean"),
            avg_attendance_rate=("attendance_rate", "mean"),
            record_count=("attendance_date", "count"),
        )
        .sort_values(by=["school_id", "year_month"])
        .reset_index(drop=True)
    )
    monthly["avg_attended_hours"] = monthly["avg_attended_hours"].round(2)
    monthly["avg_attendance_rate"] = monthly["avg_attendance_rate"].round(2)
    return monthly


def get_school_attendance_summary(monthly_attendance_df: pd.DataFrame) -> pd.DataFrame:
    """Aggregate monthly attendance into one summary row per school."""
    columns = [
        "school_id",
        "avg_monthly_attendance_rate",
        "avg_attended_hours",
        "months_observed",
        "total_records",
    ]
    if monthly_attendance_df.empty:
        return pd.DataFrame(columns=columns)

    summary = (
        monthly_attendance_df.groupby("school_id", as_index=False)
        .agg(
            avg_monthly_attendance_rate=("avg_attendance_rate", "mean"),
            avg_attended_hours=("avg_attended_hours", "mean"),
            months_observed=("year_month", "nunique"),
            total_records=("record_count", "sum"),
        )
        .sort_values(by=["avg_monthly_attendance_rate", "school_id"], ascending=[True, True])
        .reset_index(drop=True)
    )
    summary["avg_monthly_attendance_rate"] = summary["avg_monthly_attendance_rate"].round(2)
    summary["avg_attended_hours"] = summary["avg_attended_hours"].round(2)
    return summary


def get_lowest_attendance_schools(
    monthly_attendance_df: pd.DataFrame,
    top_n: int = 3,
) -> pd.DataFrame:
    """Return the top_n schools with the lowest average monthly attendance rate."""
    if top_n <= 0:
        raise ValueError("top_n must be a positive integer.")
    summary = get_school_attendance_summary(monthly_attendance_df)
    return summary.head(top_n).reset_index(drop=True)
