"""Chart generation and Markdown insight reporting for EDA & Visualization."""

import os
import re
from datetime import date
from pathlib import Path
from typing import Callable, Dict, List, Optional, Sequence, Tuple, Union

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
from matplotlib.ticker import MaxNLocator
import pandas as pd
import seaborn as sns

try:
    from .explore import (
        DEFAULT_EXPECTED_DAILY_HOURS,
        DEFAULT_PASS_THRESHOLD,
        compute_enrollment_stats,
        compute_monthly_attendance,
        filter_valid_performance,
    )
except ImportError:
    from explore import (
        DEFAULT_EXPECTED_DAILY_HOURS,
        DEFAULT_PASS_THRESHOLD,
        compute_enrollment_stats,
        compute_monthly_attendance,
        filter_valid_performance,
    )

PERFORMANCE_SECTION_START = "<!-- PERFORMANCE_ANALYSIS_START -->"
PERFORMANCE_SECTION_END = "<!-- PERFORMANCE_ANALYSIS_END -->"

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


def create_performance_distribution(
    data: Union[pd.DataFrame, Dict[str, object]],
    output_dir: Optional[Path] = None,
    filename: str = "performance_distribution.png",
    pass_threshold: float = DEFAULT_PASS_THRESHOLD,
) -> Path:
    """Generate a histogram of exam score percentages.

    Accepts either a raw cleaned performance DataFrame or the stats dict
    returned by ``compute_performance_stats``.
    """
    if isinstance(data, dict):
        scores_df = data["valid_df"]
        threshold = float(data.get("pass_threshold", pass_threshold))
    else:
        scores_df = filter_valid_performance(data)
        threshold = float(pass_threshold)

    charts_dir = _ensure_dir(output_dir if output_dir is not None else DEFAULT_OUTPUT_DIR / "charts")
    chart_path = charts_dir / filename

    fig, ax = plt.subplots(figsize=(9, 5))
    if scores_df.empty:
        ax.text(0.5, 0.5, "No Performance Data", ha="center", va="center", fontsize=12)
        ax.set_title("Distribution of Student Exam Scores (%)")
        ax.axis("off")
    else:
        show_kde = scores_df["score_pct"].nunique() > 1
        bins = min(10, max(5, int(scores_df["score_pct"].nunique())))
        sns.histplot(
            data=scores_df,
            x="score_pct",
            bins=bins,
            kde=show_kde,
            color="#2E6F95",
            edgecolor="white",
            ax=ax,
        )
        mean_score = float(scores_df["score_pct"].mean())
        ax.axvline(
            threshold,
            color="#C44E52",
            linestyle="--",
            linewidth=2,
            label=f"Pass Threshold ({threshold:g}%)",
        )
        ax.axvline(
            mean_score,
            color="#2CA02C",
            linestyle="-.",
            linewidth=2,
            label=f"Mean Score ({mean_score:.1f}%)",
        )
        ax.set_title("Distribution of Student Exam Scores (%)", fontsize=13, fontweight="bold")
        ax.set_xlabel("Exam Score (%)")
        ax.set_ylabel("Number of Exam Records")
        ax.set_xlim(0, 105)
        ax.yaxis.set_major_locator(MaxNLocator(integer=True))
        ax.legend()

    plt.tight_layout()
    fig.savefig(chart_path, dpi=150, bbox_inches="tight")
    plt.close(fig)
    return chart_path


def create_school_performance_comparison(
    school_performance_df: pd.DataFrame,
    output_dir: Optional[Path] = None,
    filename: str = "school_performance_comparison.png",
    pass_threshold: float = DEFAULT_PASS_THRESHOLD,
) -> Path:
    """Generate a bar chart comparing average exam performance across schools."""
    charts_dir = _ensure_dir(output_dir if output_dir is not None else DEFAULT_OUTPUT_DIR / "charts")
    chart_path = charts_dir / filename

    fig, ax = plt.subplots(figsize=(9, 5))
    if school_performance_df.empty:
        ax.text(0.5, 0.5, "No School Performance Data", ha="center", va="center", fontsize=12)
        ax.set_title("Average Exam Score (%) by School")
        ax.axis("off")
    else:
        ordered = school_performance_df.sort_values(
            by=["avg_score_pct", "school_id"],
            ascending=[False, True],
        )
        colors = [
            "#3B9A9C" if float(v) >= pass_threshold else "#E07A5F"
            for v in ordered["avg_score_pct"]
        ]
        bars = ax.bar(ordered["school_id"].astype(str), ordered["avg_score_pct"], color=colors, edgecolor="white")
        ax.axhline(
            pass_threshold,
            color="#C44E52",
            linestyle="--",
            linewidth=1.8,
            label=f"Pass Threshold ({pass_threshold:g}%)",
        )
        for bar in bars:
            height = bar.get_height()
            ax.text(
                bar.get_x() + bar.get_width() / 2,
                height + 1.2,
                f"{height:.1f}%",
                ha="center",
                va="bottom",
                fontsize=9,
                bbox={"boxstyle": "round,pad=0.12", "facecolor": "white", "edgecolor": "none", "alpha": 0.85},
            )
        ax.set_title("Average Exam Performance by School", fontsize=13, fontweight="bold")
        ax.set_xlabel("School ID")
        ax.set_ylabel("Average Exam Score (%)")
        ax.set_ylim(0, 108)
        ax.legend()

    plt.tight_layout()
    fig.savefig(chart_path, dpi=150, bbox_inches="tight")
    plt.close(fig)
    return chart_path


def create_attendance_vs_performance_scatter(
    merged_df: pd.DataFrame,
    output_dir: Optional[Path] = None,
    filename: str = "attendance_vs_performance.png",
) -> Path:
    """Generate a scatter plot of attendance hours vs. average exam scores per school."""
    charts_dir = _ensure_dir(output_dir if output_dir is not None else DEFAULT_OUTPUT_DIR / "charts")
    chart_path = charts_dir / filename

    fig, ax = plt.subplots(figsize=(9, 5.5))
    if merged_df.empty:
        ax.text(0.5, 0.5, "No Matching School Data", ha="center", va="center", fontsize=12)
        ax.set_title("Attendance Hours vs. Average Exam Score")
        ax.axis("off")
    else:
        x = merged_df["avg_attendance_hours"].astype(float)
        y = merged_df["avg_score_pct"].astype(float)
        ax.scatter(
            x,
            y,
            s=110,
            color="#2E6F95",
            edgecolors="white",
            linewidth=1.2,
            zorder=3,
        )

        for _, row in merged_df.iterrows():
            ax.annotate(
                str(row["school_id"]),
                (float(row["avg_attendance_hours"]), float(row["avg_score_pct"])),
                textcoords="offset points",
                xytext=(0, 10),
                ha="center",
                fontsize=9,
                fontweight="bold",
                bbox={"boxstyle": "round,pad=0.15", "facecolor": "white", "edgecolor": "none", "alpha": 0.85},
            )

        title = "Attendance Hours vs. Average Exam Score by School"
        if len(merged_df) >= 2 and x.nunique() >= 2 and y.nunique() >= 2:
            corr = float(x.corr(y))
            var_x = float(((x - x.mean()) ** 2).sum())
            if var_x > 0:
                slope = float(((x - x.mean()) * (y - y.mean())).sum() / var_x)
                intercept = float(y.mean() - slope * x.mean())
                x_line = pd.Series([float(x.min()), float(x.max())])
                ax.plot(
                    x_line,
                    slope * x_line + intercept,
                    color="#E07A5F",
                    linestyle="--",
                    linewidth=1.8,
                    label=f"Trend Line (r = {corr:.2f})",
                )
                ax.legend()
            title = f"{title} (r = {corr:.2f})"

        ax.set_title(title, fontsize=13, fontweight="bold")
        ax.set_xlabel("Average Attendance Hours (from aggregated_metrics.csv)")
        ax.set_ylabel("Average Exam Score (%)")
        x_pad = max(0.3, (float(x.max()) - float(x.min())) * 0.18) if len(x) > 1 else 0.5
        ax.set_xlim(max(0.0, float(x.min()) - x_pad), float(x.max()) + x_pad)
        ax.set_ylim(0, 105)

    plt.tight_layout()
    fig.savefig(chart_path, dpi=150, bbox_inches="tight")
    plt.close(fig)
    return chart_path


def append_performance_report(
    charts: Dict[str, Path],
    metrics: Dict[str, object],
    output_path: Optional[Path] = None,
) -> Path:
    """Append (or idempotently update) the DA-0002-W5-02 section in final_report.md."""
    report_path = Path(output_path) if output_path is not None else DEFAULT_OUTPUT_DIR / "final_report.md"
    _ensure_dir(report_path.parent)

    perf = metrics["performance"]
    school_comparison = metrics["school_comparison"]
    agg_metrics = metrics["aggregated_metrics"]
    correlation = metrics.get("attendance_score_correlation")
    data_note = metrics.get("data_note")

    threshold = float(perf["pass_threshold"])
    low_exams = perf["lowest_exams"]
    by_exam = perf["by_exam"]
    by_school = perf["by_school"]

    section_lines: List[str] = [
        PERFORMANCE_SECTION_START,
        "---",
        "",
        "## 5. Student Performance Analysis (`DA-0002-W5-02`)",
        "",
        f"**Ticket:** `DA-0002-W5-02` · **Updated:** {date.today().isoformat()}",
        "",
    ]

    if data_note:
        section_lines.extend([f"> **Note:** {data_note}", ""])

    section_lines.extend(
        [
            (
                f"> **Methodology:** Normalized score is `(score / max_score) * 100`. "
                f"Pass rate uses a configurable threshold of **{threshold:g}%** because "
                f"`cleaned_performance.csv` does not include an explicit pass/fail column."
            ),
            "",
        ]
    )

    if perf["invalid_rows"] > 0:
        section_lines.extend(
            [
                f"- _Skipped {perf['invalid_rows']} performance row(s) with missing fields, non-positive max score, or out-of-range score._",
                "",
            ]
        )

    section_lines.extend(
        [
            "### Performance Summary & Pass Rate",
            "",
            "| Metric | Value |",
            "| --- | --- |",
            f"| Valid Exam Records | {perf['total_records']} |",
            f"| Unique Students Assessed | {perf['unique_students']} |",
            f"| Exams / Subjects Covered | {perf['exam_count']} |",
            f"| Schools Covered | {perf['school_count']} |",
            f"| Average Exam Score | {perf['avg_score_pct']:.2f}% |",
            f"| Median Exam Score | {perf['median_score_pct']:.2f}% |",
            f"| Score Std. Deviation | {perf['std_score_pct']:.2f}% |",
            f"| Overall Pass Rate (Exam Records) | {perf['record_pass_rate']:.2f}% ({perf['passed_records']}/{perf['total_records']}) |",
            f"| Overall Pass Rate (Unique Students) | {perf['student_pass_rate']:.2f}% ({perf['passed_students']}/{perf['unique_students']}) |",
            "",
            "### Performance by Exam / Subject",
            "",
            _df_to_markdown(
                by_exam,
                ["exam_name", "avg_score_pct", "avg_raw_score", "avg_max_score", "pass_rate_pct", "record_count"],
                ["Exam / Subject", "Avg. Score (%)", "Avg. Raw Score", "Avg. Max Score", "Pass Rate (%)", "Records"],
                {
                    "avg_score_pct": lambda v: f"{float(v):.2f}%",
                    "avg_raw_score": lambda v: f"{float(v):.2f}",
                    "avg_max_score": lambda v: f"{float(v):.2f}",
                    "pass_rate_pct": lambda v: f"{float(v):.2f}%",
                },
            ),
            "",
            f"### Lowest-Scoring Exams / Subjects (Bottom {min(len(low_exams), len(by_exam)) if not low_exams.empty else 0})",
            "",
            _df_to_markdown(
                low_exams,
                ["exam_name", "avg_score_pct", "pass_rate_pct", "record_count"],
                ["Exam / Subject", "Avg. Score (%)", "Pass Rate (%)", "Records"],
                {
                    "avg_score_pct": lambda v: f"{float(v):.2f}%",
                    "pass_rate_pct": lambda v: f"{float(v):.2f}%",
                },
            ),
            "",
            "### Average Performance by School",
            "",
            _df_to_markdown(
                by_school,
                ["school_id", "avg_score_pct", "pass_rate_pct", "student_count", "record_count"],
                ["School ID", "Avg. Score (%)", "Pass Rate (%)", "Students", "Records"],
                {
                    "avg_score_pct": lambda v: f"{float(v):.2f}%",
                    "pass_rate_pct": lambda v: f"{float(v):.2f}%",
                },
            ),
            "",
            "### Aggregated Metrics Overview (`aggregated_metrics.csv`)",
            "",
            _df_to_markdown(
                agg_metrics,
                ["school_id", "avg_attendance_hours", "pass_rate_pct", "enrollment_count"],
                ["School ID", "Avg. Attendance Hours", "Reported Pass Rate (%)", "Enrollment Count"],
                {
                    "avg_attendance_hours": lambda v: f"{float(v):.2f}",
                    "pass_rate_pct": lambda v: f"{float(v):.2f}%",
                    "enrollment_count": lambda v: f"{int(round(float(v)))}",
                },
            ),
            "",
        ]
    )

    if "performance_distribution" in charts:
        rel_link = _relative_chart_link(charts["performance_distribution"], report_path.parent)
        section_lines.extend(
            [
                "### Visualization: Exam Score Distribution",
                "",
                f"![Distribution of Student Exam Scores]({rel_link})",
                "",
            ]
        )

    if "school_performance_comparison" in charts:
        rel_link = _relative_chart_link(charts["school_performance_comparison"], report_path.parent)
        section_lines.extend(
            [
                "### Visualization: School Performance Comparison",
                "",
                f"![Average Exam Performance by School]({rel_link})",
                "",
            ]
        )

    section_lines.extend(
        [
            "### Extension: Attendance Hours vs. Exam Score Correlation",
            "",
            _df_to_markdown(
                school_comparison,
                ["school_id", "avg_attendance_hours", "avg_score_pct", "reported_pass_rate_pct", "enrollment_count"],
                ["School ID", "Avg. Attendance Hours", "Avg. Exam Score (%)", "Reported Pass Rate (%)", "Enrollment Count"],
                {
                    "avg_attendance_hours": lambda v: f"{float(v):.2f}",
                    "avg_score_pct": lambda v: f"{float(v):.2f}%",
                    "reported_pass_rate_pct": lambda v: f"{float(v):.2f}%",
                    "enrollment_count": lambda v: f"{int(round(float(v)))}",
                },
            ),
            "",
        ]
    )

    if correlation is not None:
        section_lines.extend(
            [f"- **Pearson correlation (`r`):** `{correlation:.2f}` between school attendance hours and average exam score.", ""]
        )

    if "attendance_vs_performance" in charts:
        rel_link = _relative_chart_link(charts["attendance_vs_performance"], report_path.parent)
        section_lines.extend(
            [
                "![Attendance Hours vs. Average Exam Score]({link})".format(link=rel_link),
                "",
            ]
        )

    section_lines.extend(["### Performance Key Takeaways", ""])
    takeaways: List[str] = []
    if perf["total_records"] > 0:
        takeaways.append(
            f"**Overall pass rate:** {perf['student_pass_rate']:.2f}% of assessed students "
            f"({perf['passed_students']}/{perf['unique_students']}) and {perf['record_pass_rate']:.2f}% "
            f"of exam records met the {threshold:g}% pass threshold."
        )
    if not low_exams.empty:
        weakest = low_exams.iloc[0]
        takeaways.append(
            f"**Lowest-scoring exam/subject:** `{weakest['exam_name']}` averaged "
            f"{float(weakest['avg_score_pct']):.2f}% (pass rate: {float(weakest['pass_rate_pct']):.2f}%), "
            f"making it the top priority for targeted academic support."
        )
    if not by_school.empty:
        best_school = by_school.iloc[0]
        weakest_school = by_school.iloc[-1]
        takeaways.append(
            f"**School performance spread:** `{best_school['school_id']}` led at "
            f"{float(best_school['avg_score_pct']):.2f}% while `{weakest_school['school_id']}` "
            f"trailed at {float(weakest_school['avg_score_pct']):.2f}%."
        )
    if correlation is not None:
        direction = "positive" if correlation > 0.1 else ("negative" if correlation < -0.1 else "weak/negligible")
        takeaways.append(
            f"**Attendance–score relationship:** School attendance hours show a **{direction}** "
            f"correlation with average exam scores (`r = {correlation:.2f}`)."
        )
    if not takeaways:
        takeaways.append("Insufficient performance data to generate insights.")

    for bullet in takeaways:
        section_lines.append(f"- {bullet}")
    section_lines.extend(["", PERFORMANCE_SECTION_END, ""])

    new_section = "\n".join(section_lines)
    if report_path.exists():
        existing = report_path.read_text(encoding="utf-8")
        if PERFORMANCE_SECTION_START in existing and PERFORMANCE_SECTION_END in existing:
            start_idx = existing.index(PERFORMANCE_SECTION_START)
            end_idx = existing.index(PERFORMANCE_SECTION_END) + len(PERFORMANCE_SECTION_END)
            updated = existing[:start_idx].rstrip() + "\n\n" + new_section.lstrip()
            trailing = existing[end_idx:].lstrip()
            if trailing:
                updated = updated.rstrip() + "\n\n" + trailing
        else:
            updated = existing.rstrip() + "\n\n" + new_section
    else:
        header = (
            "# Rural Education Impact Dashboard — Final Report\n\n"
            "**Client:** Shiksha Sahyog Foundation  \n"
            "**Team:** Team-epsilon · EDA & Visualization (Reporting & Storytelling)\n\n"
        )
        updated = header + new_section

    report_path.write_text(updated, encoding="utf-8")
    return report_path


EXPECTED_REPORT_CHARTS: Tuple[Tuple[str, str, str], ...] = (
    ("Student Enrollment Breakdown", "Section 1 — Enrollment", "enrollment_breakdown.png"),
    ("Monthly Attendance Trend", "Section 2 — Attendance", "attendance_trend.png"),
    ("Attendance Rate Heatmap", "Section 2 — Attendance", "attendance_heatmap.png"),
    ("Exam Score Distribution", "Section 5 — Performance", "performance_distribution.png"),
    ("School Performance Comparison", "Section 5 — Performance", "school_performance_comparison.png"),
    ("Attendance vs. Exam Score Scatter", "Section 5 — Performance", "attendance_vs_performance.png"),
    ("Aggregated School Metrics Overview", "Executive Summary — Aggregated KPIs", "aggregated_metrics_overview.png"),
)


def create_aggregated_metrics_chart(
    agg_metrics_df: pd.DataFrame,
    output_dir: Optional[Path] = None,
    filename: str = "aggregated_metrics_overview.png",
) -> Path:
    """Generate a 3-panel bar chart overview directly from aggregated_metrics.csv."""
    charts_dir = _ensure_dir(output_dir if output_dir is not None else DEFAULT_OUTPUT_DIR / "charts")
    chart_path = charts_dir / filename

    panels = [
        ("enrollment_count", "Enrollment Count", "Students", "#2E6F95", "{:.0f}"),
        ("avg_attendance_hours", "Avg. Attendance Hours", "Hours", "#3B9A9C", "{:.2f}"),
        ("pass_rate_pct", "Reported Pass Rate (%)", "Pass Rate (%)", "#E07A5F", "{:.1f}%"),
    ]

    fig, axes = plt.subplots(1, 3, figsize=(15, 5))
    if agg_metrics_df.empty:
        for ax, (_, title, _, _, _) in zip(axes, panels):
            ax.text(0.5, 0.5, "No Data", ha="center", va="center", fontsize=12)
            ax.set_title(title)
            ax.axis("off")
    else:
        ordered = agg_metrics_df.sort_values(by="school_id")
        schools = ordered["school_id"].astype(str)
        for ax, (col, title, ylabel, color, fmt) in zip(axes, panels):
            values = ordered[col].astype(float)
            bars = ax.bar(schools, values, color=color, edgecolor="white")
            ax.set_title(title, fontsize=12, fontweight="bold")
            ax.set_xlabel("School ID")
            ax.set_ylabel(ylabel)
            top = 108.0 if col == "pass_rate_pct" else (float(values.max()) * 1.18 if len(values) else 1.0)
            ax.set_ylim(0, max(top, 1.0))
            if col == "enrollment_count":
                ax.yaxis.set_major_locator(MaxNLocator(integer=True))
            ax.tick_params(axis="x", rotation=20)
            for bar in bars:
                h = bar.get_height()
                ax.text(
                    bar.get_x() + bar.get_width() / 2,
                    h,
                    fmt.format(h),
                    ha="center",
                    va="bottom",
                    fontsize=9,
                )

    fig.suptitle(
        "Aggregated School Metrics Overview (aggregated_metrics.csv)",
        fontsize=14,
        fontweight="bold",
        y=1.02,
    )
    plt.tight_layout()
    fig.savefig(chart_path, dpi=150, bbox_inches="tight")
    plt.close(fig)
    return chart_path


def create_school_category_chart(
    category_df: pd.DataFrame,
    category_col: str,
    output_dir: Optional[Path] = None,
    filename: str = "school_category_comparison.png",
) -> Path:
    """Generate side-by-side bar charts comparing metrics across school categories."""
    charts_dir = _ensure_dir(output_dir if output_dir is not None else DEFAULT_OUTPUT_DIR / "charts")
    chart_path = charts_dir / filename

    fig, axes = plt.subplots(1, 2, figsize=(12, 4.8))
    if category_df.empty:
        for ax in axes:
            ax.text(0.5, 0.5, "No Category Data", ha="center", va="center", fontsize=12)
            ax.axis("off")
    else:
        cats = category_df["school_category"].astype(str)
        specs = [
            (axes[0], "avg_pass_rate_pct", "Avg. Pass Rate (%) by Category", "Pass Rate (%)", "#3B9A9C", "{:.1f}%", 108.0),
            (axes[1], "avg_attendance_hours", "Avg. Attendance Hours by Category", "Hours", "#2E6F95", "{:.2f}", float(category_df["avg_attendance_hours"].max()) * 1.2),
        ]
        for ax, col, title, ylabel, color, fmt, y_max in specs:
            vals = category_df[col].astype(float)
            bars = ax.bar(cats, vals, color=color, edgecolor="white")
            ax.set_title(title, fontsize=12, fontweight="bold")
            ax.set_xlabel(category_col.replace("_", " ").title())
            ax.set_ylabel(ylabel)
            ax.set_ylim(0, max(y_max, 1.0))
            ax.tick_params(axis="x", rotation=20)
            for bar in bars:
                h = bar.get_height()
                ax.text(
                    bar.get_x() + bar.get_width() / 2,
                    h,
                    fmt.format(h),
                    ha="center",
                    va="bottom",
                    fontsize=9,
                )

    fig.suptitle("Performance Comparison Across School Categories", fontsize=14, fontweight="bold", y=1.02)
    plt.tight_layout()
    fig.savefig(chart_path, dpi=150, bbox_inches="tight")
    plt.close(fig)
    return chart_path


def _format_school_category_section(
    category_col: Optional[str],
    category_df: Optional[pd.DataFrame],
    report_dir: Path,
    category_chart_path: Optional[Path] = None,
) -> List[str]:
    """Render the optional School Category Performance Comparison Markdown section."""
    lines = ["### School Category Performance Comparison", ""]
    if not category_col or category_df is None or category_df.empty:
        lines.extend(
            [
                (
                    "_No optional school-category column (`school_category`, `category`, or "
                    "`school_type`) was found in the current `aggregated_metrics.csv`. "
                    "When that column is added, this section automatically displays category-level "
                    "pass-rate and attendance comparisons._"
                ),
                "",
            ]
        )
        return lines

    lines.extend(
        [
            f"Grouped by **`{category_col}`** from `aggregated_metrics.csv`:",
            "",
            _df_to_markdown(
                category_df,
                ["school_category", "school_count", "total_enrollment", "avg_attendance_hours", "avg_pass_rate_pct"],
                ["School Category", "Schools", "Total Enrollment", "Avg. Attendance Hours", "Avg. Pass Rate (%)"],
                {
                    "avg_attendance_hours": lambda v: f"{float(v):.2f}",
                    "avg_pass_rate_pct": lambda v: f"{float(v):.2f}%",
                },
            ),
            "",
        ]
    )
    if len(category_df) >= 2:
        top_cat = category_df.iloc[0]
        low_cat = category_df.iloc[-1]
        lines.extend(
            [
                (
                    f"- **Category gap:** `{top_cat['school_category']}` led with a "
                    f"{float(top_cat['avg_pass_rate_pct']):.2f}% average pass rate "
                    f"({float(top_cat['avg_attendance_hours']):.2f} hrs), compared to "
                    f"`{low_cat['school_category']}` at {float(low_cat['avg_pass_rate_pct']):.2f}% "
                    f"({float(low_cat['avg_attendance_hours']):.2f} hrs)."
                ),
                "",
            ]
        )
    if category_chart_path is not None and Path(category_chart_path).exists():
        rel_link = _relative_chart_link(category_chart_path, report_dir)
        lines.extend([f"![School Category Performance Comparison]({rel_link})", ""])
    return lines


def generate_aggregated_only_report(
    agg_metrics_df: pd.DataFrame,
    chart_path: Path,
    output_path: Optional[Path] = None,
    category_col: Optional[str] = None,
    category_df: Optional[pd.DataFrame] = None,
    category_chart_path: Optional[Path] = None,
    data_note: Optional[str] = None,
) -> Path:
    """Generate a complete standalone final_report.md from aggregated_metrics.csv."""
    report_path = Path(output_path) if output_path is not None else DEFAULT_OUTPUT_DIR / "final_report.md"
    _ensure_dir(report_path.parent)

    total_enrollment = int(round(float(agg_metrics_df["enrollment_count"].sum()))) if not agg_metrics_df.empty else 0
    mean_hours = f"{agg_metrics_df['avg_attendance_hours'].mean():.2f} hrs" if not agg_metrics_df.empty else "N/A"
    mean_pass = f"{agg_metrics_df['pass_rate_pct'].mean():.2f}%" if not agg_metrics_df.empty else "N/A"
    school_count = int(agg_metrics_df["school_id"].nunique()) if not agg_metrics_df.empty else 0

    lines: List[str] = [
        "# Rural Education Impact Dashboard — Final Insight Report",
        "",
        "**Client:** Shiksha Sahyog Foundation  ",
        "**Team:** Team-epsilon · EDA & Visualization (Reporting & Storytelling)  ",
        "**Ticket:** `DA-0002-W5-04` (Aggregated Metrics Report)  ",
        f"**Generated:** {date.today().isoformat()}",
        "",
    ]
    if data_note:
        lines.extend([f"> **Note:** {data_note}", ""])

    rel_chart = _relative_chart_link(chart_path, report_path.parent)
    lines.extend(
        [
            "## Introduction",
            "",
            (
                "This report summarizes school-level key performance indicators from "
                "`aggregated_metrics.csv` for **Shiksha Sahyog Foundation**'s rural education "
                "programs, enabling stakeholders to compare enrollment, attendance, and pass rates "
                "across participating schools."
            ),
            "",
            "## Executive Summary & Key Aggregated Metrics",
            "",
            "| Metric | Value |",
            "| --- | --- |",
            f"| Schools Covered | {school_count} |",
            f"| Total Enrollment | {total_enrollment} |",
            f"| Mean School Attendance Hours | {mean_hours} |",
            f"| Mean Reported Pass Rate | {mean_pass} |",
            "",
            "### Key School KPIs (`aggregated_metrics.csv`)",
            "",
            _df_to_markdown(
                agg_metrics_df,
                ["school_id", "avg_attendance_hours", "pass_rate_pct", "enrollment_count"],
                ["School ID", "Avg. Attendance Hours", "Reported Pass Rate (%)", "Enrollment Count"],
                {
                    "avg_attendance_hours": lambda v: f"{float(v):.2f}",
                    "pass_rate_pct": lambda v: f"{float(v):.2f}%",
                    "enrollment_count": lambda v: f"{int(round(float(v)))}",
                },
            ),
            "",
            "### Visualization: Aggregated School Metrics Overview",
            "",
            f"![Aggregated School Metrics Overview]({rel_chart})",
            "",
        ]
    )

    lines.extend(
        _format_school_category_section(
            category_col=category_col,
            category_df=category_df,
            report_dir=report_path.parent,
            category_chart_path=category_chart_path,
        )
    )

    lines.extend(["## Key Insights & Recommendations", ""])
    if not agg_metrics_df.empty:
        by_pass = agg_metrics_df.sort_values(by=["pass_rate_pct", "school_id"], ascending=[True, True])
        lowest = by_pass.iloc[0]
        highest = by_pass.iloc[-1]
        lines.extend(
            [
                (
                    f"- **Top-performing school:** `{highest['school_id']}` leads with a "
                    f"{float(highest['pass_rate_pct']):.2f}% pass rate and "
                    f"{float(highest['avg_attendance_hours']):.2f} avg. attendance hours."
                ),
                (
                    f"- **Priority support school:** `{lowest['school_id']}` has the lowest pass rate "
                    f"({float(lowest['pass_rate_pct']):.2f}%) and "
                    f"{float(lowest['avg_attendance_hours']):.2f} avg. attendance hours."
                ),
                (
                    "- **Next step:** Provide `cleaned_enrollment.csv`, `cleaned_attendance.csv`, and "
                    "`cleaned_performance.csv` alongside `aggregated_metrics.csv` and re-run "
                    "`python src/main.py` to generate the full multi-section report."
                ),
            ]
        )
    else:
        lines.append("- No valid rows found in `aggregated_metrics.csv` to generate insights.")

    lines.append("")
    report_path.write_text("\n".join(lines), encoding="utf-8")
    return report_path


def _extract_markdown_table(text: str, heading: str) -> List[Dict[str, str]]:
    """Parse the first GitHub-flavored Markdown table under a given heading."""
    idx = text.find(heading)
    if idx == -1:
        return []

    lines = text[idx + len(heading) :].splitlines()
    table_lines: List[str] = []
    started = False
    for line in lines:
        stripped = line.strip()
        if stripped.startswith("#"):
            break
        if stripped.startswith("|") and stripped.endswith("|"):
            table_lines.append(stripped)
            started = True
        elif started:
            break

    if len(table_lines) < 3:
        return []

    headers = [cell.strip() for cell in table_lines[0].strip("|").split("|")]
    rows: List[Dict[str, str]] = []
    for row_line in table_lines[2:]:
        cells = [cell.strip() for cell in row_line.strip("|").split("|")]
        if len(cells) == len(headers):
            rows.append(dict(zip(headers, cells)))
    return rows


def _extract_section_body(text: str, start_heading: str, end_markers: Sequence[str]) -> str:
    """Extract a markdown slice starting at start_heading up to the first matching marker."""
    start_idx = text.find(start_heading)
    if start_idx == -1:
        return ""
    body = text[start_idx:]
    end_positions = [body.find(marker) for marker in end_markers if body.find(marker) > 0]
    if end_positions:
        body = body[: min(end_positions)]
    return body.strip()


def _parse_float(value: object) -> Optional[float]:
    """Safely parse a numeric string that may include % or hrs suffixes."""
    if value is None:
        return None
    match = re.search(r"-?\d+(?:\.\d+)?", str(value))
    return float(match.group(0)) if match else None


def _build_executive_metrics(
    report_text: str,
    structured_metrics: Optional[Dict[str, object]] = None,
) -> Dict[str, object]:
    """Collect unified program KPIs from structured metrics or existing report tables."""
    summary: Dict[str, object] = {
        "total_enrollments": "N/A",
        "unique_students": "N/A",
        "school_count": "N/A",
        "attendance_period": "N/A",
        "overall_attendance_rate": "N/A",
        "overall_avg_hours": "N/A",
        "avg_exam_score": "N/A",
        "student_pass_rate": "N/A",
        "record_pass_rate": "N/A",
        "agg_total_enrollment": None,
        "agg_mean_hours": None,
        "agg_mean_pass_rate": None,
        "lowest_school_id": None,
        "lowest_school_rate": None,
        "lowest_schools_list": [],
        "lowest_exam_name": None,
        "lowest_exam_score": None,
        "lowest_exam_pass_rate": None,
        "best_perf_school_id": None,
        "best_perf_school_score": None,
        "worst_perf_school_id": None,
        "worst_perf_school_score": None,
        "correlation": None,
        "agg_rows": [],
    }

    if structured_metrics:
        en = structured_metrics.get("enrollment") or {}
        ma = structured_metrics.get("monthly_attendance")
        ss = structured_metrics.get("school_summary")
        ls = structured_metrics.get("lowest_schools")
        perf = structured_metrics.get("performance") or {}
        agg_df = structured_metrics.get("aggregated_metrics")

        if en:
            summary["total_enrollments"] = str(en["total_enrollments"])
            summary["unique_students"] = str(en["unique_students"])
            summary["school_count"] = str(en["school_count"])
        if ma is not None and not ma.empty:
            summary["attendance_period"] = f"{ma['year_month'].min()} to {ma['year_month'].max()}"
            summary["overall_avg_hours"] = f"{ma['avg_attended_hours'].mean():.2f} hrs"
        if ss is not None and not ss.empty:
            summary["overall_attendance_rate"] = f"{ss['avg_monthly_attendance_rate'].mean():.2f}%"
        if ls is not None and not ls.empty:
            summary["lowest_school_id"] = str(ls.iloc[0]["school_id"])
            summary["lowest_school_rate"] = float(ls.iloc[0]["avg_monthly_attendance_rate"])
            summary["lowest_schools_list"] = [
                f"`{r['school_id']}` ({float(r['avg_monthly_attendance_rate']):.1f}%)"
                for _, r in ls.iterrows()
            ]
        if perf:
            summary["avg_exam_score"] = f"{perf['avg_score_pct']:.2f}%"
            summary["student_pass_rate"] = f"{perf['student_pass_rate']:.2f}%"
            summary["record_pass_rate"] = f"{perf['record_pass_rate']:.2f}%"
            low_exams = perf.get("lowest_exams")
            if low_exams is not None and not low_exams.empty:
                summary["lowest_exam_name"] = str(low_exams.iloc[0]["exam_name"])
                summary["lowest_exam_score"] = float(low_exams.iloc[0]["avg_score_pct"])
                summary["lowest_exam_pass_rate"] = float(low_exams.iloc[0]["pass_rate_pct"])
            by_school = perf.get("by_school")
            if by_school is not None and not by_school.empty:
                summary["best_perf_school_id"] = str(by_school.iloc[0]["school_id"])
                summary["best_perf_school_score"] = float(by_school.iloc[0]["avg_score_pct"])
                summary["worst_perf_school_id"] = str(by_school.iloc[-1]["school_id"])
                summary["worst_perf_school_score"] = float(by_school.iloc[-1]["avg_score_pct"])
        if agg_df is not None and not agg_df.empty:
            summary["agg_total_enrollment"] = int(round(float(agg_df["enrollment_count"].sum())))
            summary["agg_mean_hours"] = round(float(agg_df["avg_attendance_hours"].mean()), 2)
            summary["agg_mean_pass_rate"] = round(float(agg_df["pass_rate_pct"].mean()), 2)
            summary["agg_rows"] = [
                {
                    "School ID": str(r["school_id"]),
                    "Avg. Attendance Hours": f"{float(r['avg_attendance_hours']):.2f}",
                    "Reported Pass Rate (%)": f"{float(r['pass_rate_pct']):.2f}%",
                    "Enrollment Count": f"{int(round(float(r['enrollment_count'])))}",
                }
                for _, r in agg_df.iterrows()
            ]
        summary["correlation"] = structured_metrics.get("attendance_score_correlation")
        return summary

    # Fallback: parse values from the existing final_report.md tables.
    exec_rows = _extract_markdown_table(report_text, "## Executive Summary")
    exec_map = {r.get("Metric", ""): r.get("Value", "") for r in exec_rows}
    summary["total_enrollments"] = exec_map.get("Total Enrollments", "N/A")
    summary["unique_students"] = exec_map.get("Unique Students", "N/A")
    summary["school_count"] = exec_map.get("Schools (Enrollment Data)", "N/A")
    summary["attendance_period"] = exec_map.get("Attendance Period", "N/A")
    summary["overall_attendance_rate"] = exec_map.get("Overall Avg. Monthly Attendance Rate", "N/A")
    summary["overall_avg_hours"] = exec_map.get("Overall Avg. Attended Hours / Record", "N/A")

    low_school_rows = _extract_markdown_table(report_text, "## 3. Low-Attendance Schools")
    if low_school_rows:
        summary["lowest_school_id"] = low_school_rows[0].get("School ID")
        summary["lowest_school_rate"] = _parse_float(low_school_rows[0].get("Avg. Monthly Attendance Rate (%)"))
        summary["lowest_schools_list"] = [
            f"`{r.get('School ID')}` ({r.get('Avg. Monthly Attendance Rate (%)')})"
            for r in low_school_rows
            if r.get("School ID")
        ]

    perf_rows = _extract_markdown_table(report_text, "### Performance Summary & Pass Rate")
    perf_map = {r.get("Metric", ""): r.get("Value", "") for r in perf_rows}
    summary["avg_exam_score"] = perf_map.get("Average Exam Score", "N/A")
    summary["student_pass_rate"] = perf_map.get("Overall Pass Rate (Unique Students)", "N/A").split(" ")[0]
    summary["record_pass_rate"] = perf_map.get("Overall Pass Rate (Exam Records)", "N/A").split(" ")[0]

    low_exam_rows = _extract_markdown_table(report_text, "### Lowest-Scoring Exams / Subjects")
    if low_exam_rows:
        summary["lowest_exam_name"] = low_exam_rows[0].get("Exam / Subject")
        summary["lowest_exam_score"] = _parse_float(low_exam_rows[0].get("Avg. Score (%)"))
        summary["lowest_exam_pass_rate"] = _parse_float(low_exam_rows[0].get("Pass Rate (%)"))

    school_perf_rows = _extract_markdown_table(report_text, "### Average Performance by School")
    if school_perf_rows:
        summary["best_perf_school_id"] = school_perf_rows[0].get("School ID")
        summary["best_perf_school_score"] = _parse_float(school_perf_rows[0].get("Avg. Score (%)"))
        summary["worst_perf_school_id"] = school_perf_rows[-1].get("School ID")
        summary["worst_perf_school_score"] = _parse_float(school_perf_rows[-1].get("Avg. Score (%)"))

    agg_rows = _extract_markdown_table(report_text, "### Aggregated Metrics Overview")
    if agg_rows:
        summary["agg_rows"] = agg_rows
        enroll_vals = [_parse_float(r.get("Enrollment Count")) for r in agg_rows]
        hour_vals = [_parse_float(r.get("Avg. Attendance Hours")) for r in agg_rows]
        pass_vals = [_parse_float(r.get("Reported Pass Rate (%)")) for r in agg_rows]
        valid_enroll = [v for v in enroll_vals if v is not None]
        valid_hours = [v for v in hour_vals if v is not None]
        valid_pass = [v for v in pass_vals if v is not None]
        if valid_enroll:
            summary["agg_total_enrollment"] = int(round(sum(valid_enroll)))
        if valid_hours:
            summary["agg_mean_hours"] = round(sum(valid_hours) / len(valid_hours), 2)
        if valid_pass:
            summary["agg_mean_pass_rate"] = round(sum(valid_pass) / len(valid_pass), 2)

    corr_match = re.search(r"Pearson correlation \(`r`\):\*\*\s*`(-?\d+(?:\.\d+)?)`", report_text)
    if corr_match:
        summary["correlation"] = float(corr_match.group(1))

    return summary


def consolidate_final_report(
    report_path: Optional[Path] = None,
    charts_dir: Optional[Path] = None,
    structured_metrics: Optional[Dict[str, object]] = None,
    data_note: Optional[str] = None,
) -> Tuple[Path, List[str]]:
    """Consolidate enrollment, attendance, and performance sections into one final_report.md.

    Returns ``(report_path, missing_chart_filenames)``.
    """
    target_path = Path(report_path) if report_path is not None else DEFAULT_OUTPUT_DIR / "final_report.md"
    target_charts_dir = Path(charts_dir) if charts_dir is not None else target_path.parent / "charts"

    if not target_path.exists():
        raise FileNotFoundError(
            f"Cannot consolidate missing report: {target_path}. "
            "Run enrollment/attendance and performance steps first or pass all 4 CSV paths."
        )

    existing_text = target_path.read_text(encoding="utf-8")

    # Preserve any sample-data warning banner already present if none was supplied explicitly.
    inherited_notes: List[str] = []
    if data_note:
        inherited_notes.append(data_note)
    else:
        for match in re.findall(r"> \*\*Note:\*\* (.+)", existing_text):
            for part in match.split(" | "):
                cleaned = part.strip()
                if cleaned and cleaned not in inherited_notes:
                    inherited_notes.append(cleaned)

    metrics = _build_executive_metrics(existing_text, structured_metrics=structured_metrics)
    category_col = (structured_metrics or {}).get("school_category_col")
    category_df = (structured_metrics or {}).get("school_category_df")
    category_chart_path = (structured_metrics or {}).get("school_category_chart_path")

    # Extract body sections cleanly without duplicating previous ticket headers or recommendations.
    ea_body = _extract_section_body(
        existing_text,
        "## 1. Student Enrollment Analysis",
        (PERFORMANCE_SECTION_START, "## 5. Student Performance Analysis", "## 6. Summary & Strategic Recommendations"),
    )
    perf_body = _extract_section_body(
        existing_text,
        "## 5. Student Performance Analysis",
        (PERFORMANCE_SECTION_END, "## 6. Summary & Strategic Recommendations", "## Visualizations Index"),
    )

    # Verify all expected charts on disk and build a reference index.
    missing_charts: List[str] = []
    chart_index_lines = [
        "| Visualization | Section | File | Status |",
        "| --- | --- | --- | --- |",
    ]
    expected_charts = list(EXPECTED_REPORT_CHARTS)
    if category_chart_path is not None and Path(category_chart_path).exists():
        expected_charts.append(
            ("School Category Performance Comparison", "Executive Summary — Categories", Path(category_chart_path).name)
        )
    for title, section_label, filename in expected_charts:
        candidate = target_charts_dir / filename
        rel_link = _relative_chart_link(candidate, target_path.parent)
        if candidate.exists() and candidate.stat().st_size > 0:
            chart_index_lines.append(f"| {title} | {section_label} | [{filename}]({rel_link}) | Included |")
        else:
            missing_charts.append(filename)
            chart_index_lines.append(f"| {title} | {section_label} | `{rel_link}` | Missing |")

    # Build 3 concrete, data-backed strategic recommendations (Extension — AC 6).
    recommendations: List[str] = []
    if metrics["lowest_schools_list"]:
        schools_str = ", ".join(metrics["lowest_schools_list"])
        recommendations.append(
            f"**1. Launch targeted attendance recovery programs:** Prioritize community outreach, "
            f"parent check-ins, and transport/schedule barrier audits at the lowest-attendance schools "
            f"({schools_str})."
        )
    else:
        recommendations.append(
            "**1. Launch targeted attendance recovery programs:** Monitor monthly school attendance "
            "rates closely and intervene early whenever a school falls below program benchmarks."
        )

    if metrics["lowest_exam_name"] and metrics["lowest_exam_score"] is not None:
        subject = metrics["lowest_exam_name"]
        avg_s = metrics["lowest_exam_score"]
        pass_s = (
            f", pass rate: {metrics['lowest_exam_pass_rate']:.2f}%"
            if metrics["lowest_exam_pass_rate"] is not None
            else ""
        )
        school_clause = (
            f", with extra focus on `{metrics['worst_perf_school_id']}` "
            f"({metrics['worst_perf_school_score']:.2f}% avg. score)"
            if metrics["worst_perf_school_id"] and metrics["worst_perf_school_score"] is not None
            else ""
        )
        recommendations.append(
            f"**2. Strengthen academic remediation for weak subjects:** Introduce focused tutoring, "
            f"learning aids, and teacher coaching for **`{subject}`** (lowest average at {avg_s:.2f}%{pass_s}){school_clause}."
        )
    else:
        recommendations.append(
            "**2. Strengthen academic remediation for weak subjects:** Direct tutoring and learning "
            "materials toward the lowest-scoring exams and underperforming schools each term."
        )

    if metrics["best_perf_school_id"] and metrics["correlation"] is not None:
        r_val = float(metrics["correlation"])
        relation = "positive" if r_val > 0.1 else ("negative" if r_val < -0.1 else "weak")
        recommendations.append(
            f"**3. Replicate high-performing school practices & track KPIs jointly:** Because attendance "
            f"hours show a **{relation}** relationship with exam scores (`r = {r_val:.2f}`), document and "
            f"scale engagement practices from `{metrics['best_perf_school_id']}` "
            f"({metrics['best_perf_school_score']:.2f}% avg. score) while tracking `aggregated_metrics.csv` "
            f"KPIs monthly for donor reporting."
        )
    else:
        recommendations.append(
            "**3. Standardize KPI monitoring for donor reporting:** Refresh this consolidated report "
            "automatically after each pipeline cycle to track enrollment, attendance, and pass rates together."
        )

    # Assemble unified deliverable final_report.md.
    lines: List[str] = [
        "# Rural Education Impact Dashboard — Final Insight Report",
        "",
        "**Client:** Shiksha Sahyog Foundation  ",
        "**Team:** Team-epsilon · EDA & Visualization (Reporting & Storytelling)  ",
        "**Tickets Consolidated:** `DA-0002-W5-01`, `DA-0002-W5-02`, `DA-0002-W5-03`, `DA-0002-W5-04`  ",
        f"**Generated:** {date.today().isoformat()}",
        "",
    ]

    if inherited_notes:
        lines.extend([f"> **Note:** {' '.join(inherited_notes)}", ""])

    lines.extend(
        [
            "## Introduction",
            "",
            (
                "This report consolidates student **enrollment**, **monthly attendance**, and "
                "**academic performance** analyses for **Shiksha Sahyog Foundation**'s rural education "
                "programs. It combines outputs from the EDA & Visualization sprint tickets into a single "
                "stakeholder-ready deliverable so program leads and donors can track reach, engagement, "
                "learning outcomes, and priority areas for improvement."
            ),
            "",
            "### Contents",
            "",
            "- [Executive Summary & Key Aggregated Metrics](#executive-summary--key-aggregated-metrics)",
            "- [School Category Performance Comparison](#school-category-performance-comparison)",
            "- [1. Student Enrollment Analysis](#1-student-enrollment-analysis)",
            "- [2. Monthly Attendance Analysis](#2-monthly-attendance-analysis)",
            "- [3. Low-Attendance Schools](#3-low-attendance-schools-top-3-lowest)",
            "- [4. Key Takeaways](#4-key-takeaways)",
            "- [5. Student Performance Analysis](#5-student-performance-analysis-da-0002-w5-02)",
            "- [6. Summary & Strategic Recommendations](#6-summary--strategic-recommendations)",
            "- [Visualizations Index](#visualizations-index)",
            "",
            "---",
            "",
            "## Executive Summary & Key Aggregated Metrics",
            "",
            "| Metric | Value |",
            "| --- | --- |",
            f"| Total Enrollments (Cleaned Data) | {metrics['total_enrollments']} |",
            f"| Unique Students | {metrics['unique_students']} |",
            f"| Schools Covered (Enrollment) | {metrics['school_count']} |",
            f"| Attendance Period | {metrics['attendance_period']} |",
            f"| Overall Avg. Monthly Attendance Rate | {metrics['overall_attendance_rate']} |",
            f"| Overall Avg. Attended Hours / Record | {metrics['overall_avg_hours']} |",
            f"| Average Exam Score | {metrics['avg_exam_score']} |",
            f"| Overall Pass Rate (Unique Students) | {metrics['student_pass_rate']} |",
            f"| Overall Pass Rate (Exam Records) | {metrics['record_pass_rate']} |",
        ]
    )

    if metrics["agg_total_enrollment"] is not None:
        lines.append(f"| Total Enrollment (`aggregated_metrics.csv`) | {metrics['agg_total_enrollment']} |")
    if metrics["agg_mean_hours"] is not None:
        lines.append(f"| Mean School Attendance Hours (`aggregated_metrics.csv`) | {metrics['agg_mean_hours']:.2f} hrs |")
    if metrics["agg_mean_pass_rate"] is not None:
        lines.append(f"| Mean Reported Pass Rate (`aggregated_metrics.csv`) | {metrics['agg_mean_pass_rate']:.2f}% |")
    if metrics["correlation"] is not None:
        lines.append(f"| Attendance–Score Correlation (`r`) | `{float(metrics['correlation']):.2f}` |")

    if metrics["agg_rows"]:
        lines.extend(
            [
                "",
                "### Key School KPIs (`aggregated_metrics.csv`)",
                "",
                "| School ID | Avg. Attendance Hours | Reported Pass Rate (%) | Enrollment Count |",
                "| --- | --- | --- | --- |",
            ]
        )
        for row in metrics["agg_rows"]:
            lines.append(
                f"| {row.get('School ID', '')} | {row.get('Avg. Attendance Hours', '')} | "
                f"{row.get('Reported Pass Rate (%)', '')} | {row.get('Enrollment Count', '')} |"
            )

    overview_chart = target_charts_dir / "aggregated_metrics_overview.png"
    if overview_chart.exists() and overview_chart.stat().st_size > 0:
        rel_overview = _relative_chart_link(overview_chart, target_path.parent)
        lines.extend(
            [
                "",
                "### Visualization: Aggregated School Metrics Overview",
                "",
                f"![Aggregated School Metrics Overview]({rel_overview})",
            ]
        )

    lines.append("")
    lines.extend(
        _format_school_category_section(
            category_col=category_col,
            category_df=category_df,
            report_dir=target_path.parent,
            category_chart_path=category_chart_path,
        )
    )

    if ea_body:
        lines.extend(["", "---", "", ea_body])

    if perf_body:
        lines.extend(["", PERFORMANCE_SECTION_START, "---", "", perf_body, "", PERFORMANCE_SECTION_END])

    lines.extend(
        [
            "",
            "---",
            "",
            "## 6. Summary & Strategic Recommendations",
            "",
            (
                "Bringing enrollment, attendance, and assessment data together shows clear school-level "
                "and subject-level opportunities to improve rural student outcomes:"
            ),
            "",
        ]
    )
    for rec in recommendations:
        lines.append(f"- {rec}")

    lines.extend(
        [
            "",
            "---",
            "",
            "## Visualizations Index",
            "",
            *chart_index_lines,
            "",
        ]
    )

    if missing_charts:
        lines.extend(
            [
                f"> **Warning:** Missing chart file(s): {', '.join(f'`{name}`' for name in missing_charts)}. Re-run with `--mode all` to regenerate.",
                "",
            ]
        )

    target_path.write_text("\n".join(lines), encoding="utf-8")
    return target_path, missing_charts
