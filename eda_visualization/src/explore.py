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

PERFORMANCE_REQUIRED_COLUMNS = (
    "student_id",
    "school_id",
    "exam_name",
    "score",
    "max_score",
)

AGGREGATED_METRICS_REQUIRED_COLUMNS = (
    "school_id",
    "avg_attendance_hours",
    "pass_rate",
    "enrollment_count",
)

DEFAULT_EXPECTED_DAILY_HOURS = 8.0
DEFAULT_PASS_THRESHOLD = 40.0
SCHOOL_CATEGORY_CANDIDATES = ("school_category", "category", "school_type")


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


def load_performance_data(
    performance_path: Path,
    aggregated_metrics_path: Path,
) -> Tuple[pd.DataFrame, pd.DataFrame]:
    """Read and parse cleaned performance and aggregated metrics CSV files."""
    performance_df = load_csv(
        performance_path,
        PERFORMANCE_REQUIRED_COLUMNS,
        "Cleaned performance CSV",
    )
    metrics_df = load_csv(
        aggregated_metrics_path,
        AGGREGATED_METRICS_REQUIRED_COLUMNS,
        "Aggregated metrics CSV",
    )

    performance_df = performance_df.copy()
    performance_df["score"] = pd.to_numeric(performance_df["score"], errors="coerce")
    performance_df["max_score"] = pd.to_numeric(performance_df["max_score"], errors="coerce")

    metrics_df = metrics_df.copy()
    for col in ("avg_attendance_hours", "pass_rate", "enrollment_count"):
        metrics_df[col] = pd.to_numeric(metrics_df[col], errors="coerce")

    return performance_df, metrics_df


def filter_valid_performance(performance_df: pd.DataFrame) -> pd.DataFrame:
    """Return performance rows with valid IDs, exam name, positive max_score, and valid score."""
    _validate_columns(performance_df, PERFORMANCE_REQUIRED_COLUMNS, "Performance data")
    if performance_df.empty:
        return performance_df.copy()

    df = performance_df.copy()
    df["student_id"] = _normalize_id(df["student_id"])
    df["school_id"] = _normalize_id(df["school_id"])
    df["exam_name"] = _normalize_id(df["exam_name"])
    df["score"] = pd.to_numeric(df["score"], errors="coerce")
    df["max_score"] = pd.to_numeric(df["max_score"], errors="coerce")

    df = df.dropna(subset=["student_id", "school_id", "exam_name", "score", "max_score"])
    df = df[(df["max_score"] > 0) & (df["score"] >= 0) & (df["score"] <= df["max_score"])]

    df["student_id"] = df["student_id"].astype(str)
    df["school_id"] = df["school_id"].astype(str)
    df["exam_name"] = df["exam_name"].astype(str)
    df["score_pct"] = (df["score"] / df["max_score"]) * 100.0
    return df.reset_index(drop=True)


def filter_valid_aggregated_metrics(metrics_df: pd.DataFrame) -> pd.DataFrame:
    """Normalize school IDs and drop rows with invalid aggregated metric values."""
    _validate_columns(
        metrics_df,
        AGGREGATED_METRICS_REQUIRED_COLUMNS,
        "Aggregated metrics data",
    )
    if metrics_df.empty:
        return metrics_df.copy()

    df = metrics_df.copy()
    df["school_id"] = _normalize_id(df["school_id"])
    for col in ("avg_attendance_hours", "pass_rate", "enrollment_count"):
        df[col] = pd.to_numeric(df[col], errors="coerce")

    df = df.dropna(subset=["school_id", "avg_attendance_hours", "pass_rate", "enrollment_count"])
    df = df[df["avg_attendance_hours"] >= 0]
    df["school_id"] = df["school_id"].astype(str)

    # Convert fractional pass rates (e.g., 0.85 from README contract) to percentages.
    df["pass_rate_pct"] = df["pass_rate"].apply(
        lambda v: v * 100.0 if 0.0 <= v <= 1.0 else v
    )
    return df.reset_index(drop=True)


def compute_performance_stats(
    performance_df: pd.DataFrame,
    pass_threshold: float = DEFAULT_PASS_THRESHOLD,
    low_exams_n: int = 3,
) -> Dict[str, object]:
    """Compute pass rates, exam-level averages, lowest exams, and school averages."""
    _validate_columns(performance_df, PERFORMANCE_REQUIRED_COLUMNS, "Performance data")
    if not (0 < pass_threshold <= 100):
        raise ValueError("pass_threshold must be between 0 (exclusive) and 100 (inclusive).")
    if low_exams_n <= 0:
        raise ValueError("low_exams_n must be a positive integer.")

    valid_df = filter_valid_performance(performance_df)
    invalid_rows = int(len(performance_df) - len(valid_df))

    exam_cols = ["exam_name", "avg_score_pct", "avg_raw_score", "avg_max_score", "pass_rate_pct", "record_count"]
    school_cols = ["school_id", "avg_score_pct", "pass_rate_pct", "student_count", "record_count"]

    if valid_df.empty:
        return {
            "total_records": 0,
            "invalid_rows": invalid_rows,
            "unique_students": 0,
            "school_count": 0,
            "exam_count": 0,
            "pass_threshold": float(pass_threshold),
            "avg_score_pct": 0.0,
            "median_score_pct": 0.0,
            "std_score_pct": 0.0,
            "record_pass_rate": 0.0,
            "student_pass_rate": 0.0,
            "passed_records": 0,
            "passed_students": 0,
            "valid_df": valid_df,
            "by_exam": pd.DataFrame(columns=exam_cols),
            "lowest_exams": pd.DataFrame(columns=exam_cols),
            "by_school": pd.DataFrame(columns=school_cols),
        }

    valid_df = valid_df.copy()
    valid_df["passed"] = valid_df["score_pct"] >= float(pass_threshold)

    student_scores = valid_df.groupby("student_id", as_index=False)["score_pct"].mean()
    student_scores["passed"] = student_scores["score_pct"] >= float(pass_threshold)

    by_exam = (
        valid_df.groupby("exam_name", as_index=False)
        .agg(
            avg_score_pct=("score_pct", "mean"),
            avg_raw_score=("score", "mean"),
            avg_max_score=("max_score", "mean"),
            pass_rate_pct=("passed", lambda s: s.mean() * 100.0),
            record_count=("score_pct", "count"),
        )
        .sort_values(by=["avg_score_pct", "exam_name"], ascending=[True, True])
        .reset_index(drop=True)
    )
    for col in ("avg_score_pct", "avg_raw_score", "avg_max_score", "pass_rate_pct"):
        by_exam[col] = by_exam[col].round(2)

    by_school = (
        valid_df.groupby("school_id", as_index=False)
        .agg(
            avg_score_pct=("score_pct", "mean"),
            pass_rate_pct=("passed", lambda s: s.mean() * 100.0),
            student_count=("student_id", "nunique"),
            record_count=("score_pct", "count"),
        )
        .sort_values(by=["avg_score_pct", "school_id"], ascending=[False, True])
        .reset_index(drop=True)
    )
    for col in ("avg_score_pct", "pass_rate_pct"):
        by_school[col] = by_school[col].round(2)

    std_val = valid_df["score_pct"].std(ddof=1)
    std_score_pct = round(float(std_val), 2) if pd.notna(std_val) else 0.0

    return {
        "total_records": int(len(valid_df)),
        "invalid_rows": invalid_rows,
        "unique_students": int(len(student_scores)),
        "school_count": int(valid_df["school_id"].nunique()),
        "exam_count": int(valid_df["exam_name"].nunique()),
        "pass_threshold": float(pass_threshold),
        "avg_score_pct": round(float(valid_df["score_pct"].mean()), 2),
        "median_score_pct": round(float(valid_df["score_pct"].median()), 2),
        "std_score_pct": std_score_pct,
        "record_pass_rate": round(float(valid_df["passed"].mean() * 100.0), 2),
        "student_pass_rate": round(float(student_scores["passed"].mean() * 100.0), 2),
        "passed_records": int(valid_df["passed"].sum()),
        "passed_students": int(student_scores["passed"].sum()),
        "valid_df": valid_df,
        "by_exam": by_exam,
        "lowest_exams": by_exam.head(low_exams_n).reset_index(drop=True),
        "by_school": by_school,
    }


def merge_attendance_and_performance(
    performance_df: pd.DataFrame,
    aggregated_metrics_df: pd.DataFrame,
) -> pd.DataFrame:
    """Join school-level attendance hours with exam scores for correlation analysis."""
    valid_perf = filter_valid_performance(performance_df)
    valid_metrics = filter_valid_aggregated_metrics(aggregated_metrics_df)

    columns = [
        "school_id",
        "avg_attendance_hours",
        "avg_score_pct",
        "reported_pass_rate_pct",
        "enrollment_count",
        "record_count",
    ]
    if valid_perf.empty or valid_metrics.empty:
        return pd.DataFrame(columns=columns)

    perf_by_school = (
        valid_perf.groupby("school_id", as_index=False)
        .agg(
            avg_score_pct=("score_pct", "mean"),
            record_count=("score_pct", "count"),
        )
    )
    metrics_by_school = (
        valid_metrics.groupby("school_id", as_index=False)
        .agg(
            avg_attendance_hours=("avg_attendance_hours", "mean"),
            reported_pass_rate_pct=("pass_rate_pct", "mean"),
            enrollment_count=("enrollment_count", "mean"),
        )
    )

    merged = (
        metrics_by_school.merge(perf_by_school, on="school_id", how="inner")
        .sort_values(by="school_id")
        .reset_index(drop=True)
    )
    if merged.empty:
        return pd.DataFrame(columns=columns)

    for col in ("avg_attendance_hours", "avg_score_pct", "reported_pass_rate_pct", "enrollment_count"):
        merged[col] = merged[col].round(2)

    return merged[columns]


def compute_school_category_comparison(
    aggregated_metrics_df: pd.DataFrame,
) -> Tuple[Optional[str], pd.DataFrame]:
    """Compare performance metrics across school categories if a category column exists.

    Looks for an optional column matching ``SCHOOL_CATEGORY_CANDIDATES``
    (``school_category``, ``category``, or ``school_type``). Returns
    ``(column_name, summary_df)`` or ``(None, empty_df)`` when unavailable.
    """
    columns = [
        "school_category",
        "school_count",
        "total_enrollment",
        "avg_attendance_hours",
        "avg_pass_rate_pct",
    ]
    category_col = next(
        (col for col in SCHOOL_CATEGORY_CANDIDATES if col in aggregated_metrics_df.columns),
        None,
    )
    if category_col is None or aggregated_metrics_df.empty:
        return None, pd.DataFrame(columns=columns)

    valid_df = filter_valid_aggregated_metrics(aggregated_metrics_df)
    if valid_df.empty:
        return None, pd.DataFrame(columns=columns)

    valid_df = valid_df.copy()
    valid_df["school_category"] = _normalize_id(valid_df[category_col])
    valid_df = valid_df.dropna(subset=["school_category"])
    if valid_df.empty:
        return None, pd.DataFrame(columns=columns)

    valid_df["school_category"] = valid_df["school_category"].astype(str)
    grouped = (
        valid_df.groupby("school_category", as_index=False)
        .agg(
            school_count=("school_id", "nunique"),
            total_enrollment=("enrollment_count", "sum"),
            avg_attendance_hours=("avg_attendance_hours", "mean"),
            avg_pass_rate_pct=("pass_rate_pct", "mean"),
        )
        .sort_values(by=["avg_pass_rate_pct", "school_category"], ascending=[False, True])
        .reset_index(drop=True)
    )
    grouped["total_enrollment"] = grouped["total_enrollment"].round(0).astype(int)
    grouped["avg_attendance_hours"] = grouped["avg_attendance_hours"].round(2)
    grouped["avg_pass_rate_pct"] = grouped["avg_pass_rate_pct"].round(2)
    return category_col, grouped[columns]
