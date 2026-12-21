"""Chart generation and Markdown insight reporting for EDA & Visualization."""

import os
from datetime import date
from pathlib import Path
from typing import Callable, Dict, List, Optional, Sequence, Union

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
from matplotlib.ticker import MaxNLocator
import pandas as pd
import seaborn as sns

try:
    from .explore import (
        DEFAULT_EXPECTED_DAILY_HOURS,
        compute_enrollment_stats,
        compute_monthly_attendance,
    )
except ImportError:
    from explore import (
        DEFAULT_EXPECTED_DAILY_HOURS,
        compute_enrollment_stats,
        compute_monthly_attendance,
    )

sns.set_theme(style="whitegrid", palette="deep")

DEFAULT_OUTPUT_DIR = Path(__file__).resolve().parent.parent / "data"


def _ensure_dir(path: Path) -> Path:
    """Create a directory if it does not already exist."""
    directory = Path(path)
    directory.mkdir(parents=True, exist_ok=True)
    return directory


def _df_to_markdown(
    df: pd.DataFrame,
    columns: Sequence[str],
    headers: Sequence[str],
    formatters: Optional[Dict[str, Callable[[object], str]]] = None,
) -> str:
    """Render a DataFrame as a GitHub-flavored Markdown table without extra deps."""
    if df.empty:
        return "_No records available._"

    formatters = formatters or {}
    lines = [
        "| " + " | ".join(headers) + " |",
        "| " + " | ".join("---" for _ in headers) + " |",
    ]
    for _, row in df.iterrows():
        cells = []
        for col in columns:
            value = row[col]
            if col in formatters:
                cells.append(formatters[col](value))
            else:
                cells.append(str(value))
        lines.append("| " + " | ".join(cells) + " |")
    return "\n".join(lines)


def create_enrollment_report(
    data: Union[pd.DataFrame, Dict[str, object]],
    output_dir: Optional[Path] = None,
    filename: str = "enrollment_breakdown.png",
) -> Dict[str, object]:
    """Generate enrollment breakdown bar charts (grade, gender, category).

    Accepts either a raw cleaned enrollment DataFrame or the stats dict
    returned by ``compute_enrollment_stats``.
    """
    stats = compute_enrollment_stats(data) if isinstance(data, pd.DataFrame) else data
    charts_dir = _ensure_dir(output_dir if output_dir is not None else DEFAULT_OUTPUT_DIR / "charts")
    chart_path = charts_dir / filename

    panels = [
        ("by_grade", "grade", "Enrollments by Grade", "Grade", "#2E6F95"),
        ("by_gender", "gender", "Enrollments by Gender", "Gender", "#3B9A9C"),
        ("by_category", "category", "Enrollments by Category", "Category", "#E07A5F"),
    ]

    fig, axes = plt.subplots(1, 3, figsize=(15, 5))
    for ax, (key, col, title, xlabel, color) in zip(axes, panels):
        panel_df = stats[key]
        if panel_df.empty:
            ax.text(0.5, 0.5, "No Data", ha="center", va="center", fontsize=12)
            ax.set_title(title)
            ax.axis("off")
            continue

        x_vals = panel_df[col].astype(str)
        y_vals = panel_df["count"]
        bars = ax.bar(x_vals, y_vals, color=color, edgecolor="white")
        ax.set_title(title, fontsize=12, fontweight="bold")
        ax.set_xlabel(xlabel)
        ax.set_ylabel("Number of Students")
        ax.set_ylim(0, max(y_vals) * 1.18 if len(y_vals) else 1)
        ax.yaxis.set_major_locator(MaxNLocator(integer=True))
        ax.tick_params(axis="x", rotation=20)
        for bar in bars:
            height = bar.get_height()
            ax.text(
                bar.get_x() + bar.get_width() / 2,
                height,
                f"{int(height)}",
                ha="center",
                va="bottom",
                fontsize=9,
            )

    fig.suptitle(
        f"Student Enrollment Breakdown (Total: {stats['total_enrollments']})",
        fontsize=14,
        fontweight="bold",
        y=1.02,
    )
    plt.tight_layout()
    fig.savefig(chart_path, dpi=150, bbox_inches="tight")
    plt.close(fig)

    return {"metrics": stats, "chart_path": chart_path}


def create_attendance_trend(
    monthly_attendance_df: pd.DataFrame,
    output_dir: Optional[Path] = None,
    filename: str = "attendance_trend.png",
) -> Path:
    """Generate a line chart of monthly attendance rates per school."""
    charts_dir = _ensure_dir(output_dir if output_dir is not None else DEFAULT_OUTPUT_DIR / "charts")
    chart_path = charts_dir / filename

    fig, ax = plt.subplots(figsize=(10, 5))
    if monthly_attendance_df.empty:
        ax.text(0.5, 0.5, "No Attendance Data", ha="center", va="center", fontsize=12)
        ax.set_title("Monthly Attendance Rate Trend by School")
        ax.axis("off")
    else:
        ordered_months = sorted(monthly_attendance_df["year_month"].astype(str).unique())
        month_to_pos = {month: idx for idx, month in enumerate(ordered_months)}

        plot_df = monthly_attendance_df.copy()
        plot_df["year_month"] = plot_df["year_month"].astype(str)
        plot_df["_x"] = plot_df["year_month"].map(month_to_pos)
        plot_df = plot_df.sort_values(by=["_x", "school_id"])

        sns.lineplot(
            data=plot_df,
            x="_x",
            y="avg_attendance_rate",
            hue="school_id",
            marker="o",
            linewidth=2,
            ax=ax,
        )

        overall_monthly = (
            plot_df.groupby("_x")["avg_attendance_rate"]
            .mean()
            .reset_index()
            .sort_values(by="_x")
        )
        ax.plot(
            overall_monthly["_x"],
            overall_monthly["avg_attendance_rate"],
            color="#222222",
            linestyle="--",
            linewidth=2,
            marker="s",
            markersize=4,
            label="Overall Avg",
        )

        ax.set_xticks(range(len(ordered_months)))
        ax.set_xticklabels(ordered_months, rotation=30)
        ax.set_title("Monthly Attendance Rate Trend by School", fontsize=13, fontweight="bold")
        ax.set_xlabel("Month")
        ax.set_ylabel("Average Attendance Rate (%)")
        ax.set_ylim(0, 105)
        ax.legend(title="School ID", bbox_to_anchor=(1.02, 1), loc="upper left")

    plt.tight_layout()
    fig.savefig(chart_path, dpi=150, bbox_inches="tight")
    plt.close(fig)
    return chart_path


def create_attendance_heatmap(
    data: pd.DataFrame,
    output_dir: Optional[Path] = None,
    filename: str = "attendance_heatmap.png",
    expected_daily_hours: float = DEFAULT_EXPECTED_DAILY_HOURS,
) -> Path:
    """Generate a school-by-month attendance rate heatmap.

    Accepts either a monthly attendance DataFrame (from
    ``compute_monthly_attendance``) or raw cleaned attendance data.
    """
    if "year_month" in data.columns and "avg_attendance_rate" in data.columns:
        monthly_df = data
    else:
        monthly_df = compute_monthly_attendance(data, expected_daily_hours=expected_daily_hours)

    charts_dir = _ensure_dir(output_dir if output_dir is not None else DEFAULT_OUTPUT_DIR / "charts")
    chart_path = charts_dir / filename

    fig, ax = plt.subplots(figsize=(10, max(3.5, 0.7 * max(1, monthly_df["school_id"].nunique()))))
    if monthly_df.empty:
        ax.text(0.5, 0.5, "No Attendance Data", ha="center", va="center", fontsize=12)
        ax.set_title("Attendance Rate Heatmap (School vs. Month)")
        ax.axis("off")
    else:
        pivot = monthly_df.pivot(
            index="school_id",
            columns="year_month",
            values="avg_attendance_rate",
        )
        pivot = pivot.reindex(sorted(pivot.columns), axis=1)
        sns.heatmap(
            pivot,
            annot=True,
            fmt=".1f",
            cmap="RdYlGn",
            vmin=0,
            vmax=100,
            linewidths=0.5,
            cbar_kws={"label": "Attendance Rate (%)"},
            ax=ax,
        )
        ax.set_title("Average Monthly Attendance Rate (%) by School", fontsize=13, fontweight="bold")
        ax.set_xlabel("Month")
        ax.set_ylabel("School ID")

    plt.tight_layout()
    fig.savefig(chart_path, dpi=150, bbox_inches="tight")
    plt.close(fig)
    return chart_path


def _relative_chart_link(chart_path: Path, report_dir: Path) -> str:
    """Return a POSIX-style relative path from the report directory to a chart."""
    rel = os.path.relpath(Path(chart_path).resolve(), Path(report_dir).resolve())
    return rel.replace("\\", "/")


def generate_insight_report(
    charts: Dict[str, Path],
    metrics: Dict[str, object],
    output_path: Optional[Path] = None,
) -> Path:
    """Compile enrollment stats, attendance metrics, and charts into final_report.md."""
    report_path = Path(output_path) if output_path is not None else DEFAULT_OUTPUT_DIR / "final_report.md"
    _ensure_dir(report_path.parent)

    enrollment = metrics["enrollment"]
    monthly_attendance = metrics["monthly_attendance"]
    school_summary = metrics["school_summary"]
    lowest_schools = metrics["lowest_schools"]
    expected_hours = metrics.get("expected_daily_hours", DEFAULT_EXPECTED_DAILY_HOURS)
    top_n = int(metrics.get("top_n", 3))
    data_note = metrics.get("data_note")
    invalid_attendance_rows = int(metrics.get("invalid_attendance_rows", 0))

    overall_rate = (
        f"{school_summary['avg_monthly_attendance_rate'].mean():.2f}%"
        if not school_summary.empty
        else "N/A"
    )
    overall_hours = (
        f"{monthly_attendance['avg_attended_hours'].mean():.2f} hrs"
        if not monthly_attendance.empty
        else "N/A"
    )
    month_range = (
        f"{monthly_attendance['year_month'].min()} to {monthly_attendance['year_month'].max()}"
        if not monthly_attendance.empty
        else "N/A"
    )

    lines: List[str] = [
        "# Rural Education Impact Dashboard — Enrollment & Attendance Report",
        "",
        f"**Client:** Shiksha Sahyog Foundation  ",
        f"**Team:** Team-epsilon · EDA & Visualization (Reporting & Storytelling)  ",
        f"**Ticket:** `DA-0002-W5-01`  ",
        f"**Generated:** {date.today().isoformat()}",
        "",
    ]

    if data_note:
        lines.extend([f"> **Note:** {data_note}", ""])

    lines.extend(
        [
            "## Executive Summary",
            "",
            "| Metric | Value |",
            "| --- | --- |",
            f"| Total Enrollments | {enrollment['total_enrollments']} |",
            f"| Unique Students | {enrollment['unique_students']} |",
            f"| Schools (Enrollment Data) | {enrollment['school_count']} |",
            f"| Attendance Period | {month_range} |",
            f"| Overall Avg. Monthly Attendance Rate | {overall_rate} |",
            f"| Overall Avg. Attended Hours / Record | {overall_hours} |",
            "",
            "---",
            "",
            "## 1. Student Enrollment Analysis",
            "",
            f"- **Total Enrollments:** {enrollment['total_enrollments']}",
            f"- **Unique Students:** {enrollment['unique_students']}",
        ]
    )

    if enrollment["duplicate_student_rows"] > 0:
        lines.append(
            f"- **Duplicate `student_id` Rows Detected:** {enrollment['duplicate_student_rows']}"
        )

    lines.extend(
        [
            "",
            "### Enrollment by Grade",
            "",
            _df_to_markdown(
                enrollment["by_grade"],
                ["grade", "count", "percentage"],
                ["Grade", "Student Count", "Share (%)"],
                {"percentage": lambda v: f"{float(v):.2f}%"},
            ),
            "",
            "### Enrollment by Gender",
            "",
            _df_to_markdown(
                enrollment["by_gender"],
                ["gender", "count", "percentage"],
                ["Gender", "Student Count", "Share (%)"],
                {"percentage": lambda v: f"{float(v):.2f}%"},
            ),
            "",
            "### Enrollment by Category",
            "",
            _df_to_markdown(
                enrollment["by_category"],
                ["category", "count", "percentage"],
                ["Category", "Student Count", "Share (%)"],
                {"percentage": lambda v: f"{float(v):.2f}%"},
            ),
            "",
        ]
    )

    if "enrollment_breakdown" in charts:
        rel_link = _relative_chart_link(charts["enrollment_breakdown"], report_path.parent)
        lines.extend(
            [
                "### Visualization: Enrollment Breakdown",
                "",
                f"![Student Enrollment Breakdown]({rel_link})",
                "",
            ]
        )

    lines.extend(
        [
            "---",
            "",
            "## 2. Monthly Attendance Analysis",
            "",
            (
                f"> **Methodology:** `cleaned_attendance.csv` provides `attended_hours` without "
                f"an expected-hours column. Monthly attendance rate is computed assuming "
                f"**{expected_hours:g} expected hours/day**, capped to `[0%, 100%]`: "
                f"`clip(attended_hours / {expected_hours:g}, 0, 1) * 100`."
            ),
            "",
        ]
    )

    if invalid_attendance_rows > 0:
        lines.extend(
            [
                f"- _Skipped {invalid_attendance_rows} attendance row(s) with missing school, invalid date, non-numeric hours, or negative hours._",
                "",
            ]
        )

    lines.extend(
        [
            "### Average Monthly Attendance Rate per School",
            "",
            _df_to_markdown(
                monthly_attendance,
                [
                    "school_id",
                    "year_month",
                    "avg_attended_hours",
                    "avg_attendance_rate",
                    "record_count",
                ],
                [
                    "School ID",
                    "Month",
                    "Avg. Attended Hours",
                    "Avg. Attendance Rate (%)",
                    "Records",
                ],
                {
                    "avg_attended_hours": lambda v: f"{float(v):.2f}",
                    "avg_attendance_rate": lambda v: f"{float(v):.2f}%",
                },
            ),
            "",
            "### School-Level Average Attendance Summary",
            "",
            _df_to_markdown(
                school_summary,
                [
                    "school_id",
                    "avg_monthly_attendance_rate",
                    "avg_attended_hours",
                    "months_observed",
                    "total_records",
                ],
                [
                    "School ID",
                    "Avg. Monthly Attendance Rate (%)",
                    "Avg. Attended Hours",
                    "Months Observed",
                    "Total Records",
                ],
                {
                    "avg_monthly_attendance_rate": lambda v: f"{float(v):.2f}%",
                    "avg_attended_hours": lambda v: f"{float(v):.2f}",
                },
            ),
            "",
        ]
    )

    if "attendance_trend" in charts:
        rel_link = _relative_chart_link(charts["attendance_trend"], report_path.parent)
        lines.extend(
            [
                "### Visualization: Monthly Attendance Trend",
                "",
                f"![Monthly Attendance Rate Trend]({rel_link})",
                "",
            ]
        )

    if "attendance_heatmap" in charts:
        rel_link = _relative_chart_link(charts["attendance_heatmap"], report_path.parent)
        lines.extend(
            [
                "### Visualization: Attendance Rate Heatmap",
                "",
                f"![Attendance Rate Heatmap]({rel_link})",
                "",
            ]
        )

    lines.extend(
        [
            "---",
            "",
            f"## 3. Low-Attendance Schools (Top {min(top_n, len(lowest_schools)) if not lowest_schools.empty else top_n} Lowest)",
            "",
            _df_to_markdown(
                lowest_schools,
                [
                    "school_id",
                    "avg_monthly_attendance_rate",
                    "avg_attended_hours",
                    "months_observed",
                    "total_records",
                ],
                [
                    "School ID",
                    "Avg. Monthly Attendance Rate (%)",
                    "Avg. Attended Hours",
                    "Months Observed",
                    "Total Records",
                ],
                {
                    "avg_monthly_attendance_rate": lambda v: f"{float(v):.2f}%",
                    "avg_attended_hours": lambda v: f"{float(v):.2f}",
                },
            ),
            "",
        ]
    )

    lines.extend(["---", "", "## 4. Key Takeaways", ""])
    takeaways: List[str] = []

    if not enrollment["by_grade"].empty:
        top_grade = enrollment["by_grade"].sort_values(by=["count", "grade"], ascending=[False, True]).iloc[0]
        takeaways.append(
            f"**Largest grade cohort:** Grade {top_grade['grade']} with {int(top_grade['count'])} "
            f"student(s) ({float(top_grade['percentage']):.2f}%)."
        )
    if not enrollment["by_gender"].empty:
        top_gender = enrollment["by_gender"].iloc[0]
        takeaways.append(
            f"**Gender split leader:** {top_gender['gender']} accounts for "
            f"{int(top_gender['count'])} enrollment(s) ({float(top_gender['percentage']):.2f}%)."
        )
    if not enrollment["by_category"].empty:
        top_cat = enrollment["by_category"].iloc[0]
        takeaways.append(
            f"**Largest category group:** {top_cat['category']} with "
            f"{int(top_cat['count'])} enrollment(s) ({float(top_cat['percentage']):.2f}%)."
        )
    if not lowest_schools.empty:
        lowest = lowest_schools.iloc[0]
        highest = school_summary.iloc[-1]
        takeaways.append(
            f"**Attendance gap:** `{lowest['school_id']}` recorded the lowest average monthly "
            f"attendance ({float(lowest['avg_monthly_attendance_rate']):.2f}%), compared to "
            f"`{highest['school_id']}` at {float(highest['avg_monthly_attendance_rate']):.2f}%."
        )
        low_ids = ", ".join(f"`{sid}`" for sid in lowest_schools["school_id"].tolist())
        takeaways.append(
            f"**Recommended follow-up:** Prioritize attendance outreach and root-cause review "
            f"for {low_ids}."
        )
    if not takeaways:
        takeaways.append("Insufficient data to generate insights.")

    for bullet in takeaways:
        lines.append(f"- {bullet}")
    lines.append("")

    report_path.write_text("\n".join(lines), encoding="utf-8")
    return report_path
