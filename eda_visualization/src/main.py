"""CLI entrypoint for EDA & Visualization (ticket DA-0002-W5-01)."""

import argparse
import sys
from pathlib import Path
from typing import Dict, Optional, Sequence

PACKAGE_ROOT = Path(__file__).resolve().parent.parent
REPO_ROOT = PACKAGE_ROOT.parent
DEFAULT_ENROLLMENT_PATH = REPO_ROOT / "data_analytics_pipeline" / "data" / "cleaned_enrollment.csv"
DEFAULT_ATTENDANCE_PATH = REPO_ROOT / "data_analytics_pipeline" / "data" / "cleaned_attendance.csv"
DEFAULT_OUTPUT_DIR = PACKAGE_ROOT / "data"

try:
    from .explore import (
        DEFAULT_EXPECTED_DAILY_HOURS,
        compute_enrollment_stats,
        compute_monthly_attendance,
        filter_valid_attendance,
        get_lowest_attendance_schools,
        get_school_attendance_summary,
        load_cleaned_data,
    )
    from .visualize import (
        create_attendance_heatmap,
        create_attendance_trend,
        create_enrollment_report,
        generate_insight_report,
    )
except ImportError:
    from explore import (
        DEFAULT_EXPECTED_DAILY_HOURS,
        compute_enrollment_stats,
        compute_monthly_attendance,
        filter_valid_attendance,
        get_lowest_attendance_schools,
        get_school_attendance_summary,
        load_cleaned_data,
    )
    from visualize import (
        create_attendance_heatmap,
        create_attendance_trend,
        create_enrollment_report,
        generate_insight_report,
    )


def run_pipeline(
    enrollment_path: Path = DEFAULT_ENROLLMENT_PATH,
    attendance_path: Path = DEFAULT_ATTENDANCE_PATH,
    output_dir: Path = DEFAULT_OUTPUT_DIR,
    expected_daily_hours: float = DEFAULT_EXPECTED_DAILY_HOURS,
    top_n: int = 3,
    data_note: Optional[str] = None,
) -> Dict[str, Path]:
    """Load cleaned CSVs, compute insights, render charts, and save final_report.md."""
    enrollment_df, attendance_df = load_cleaned_data(enrollment_path, attendance_path)

    valid_attendance_count = int(len(filter_valid_attendance(attendance_df)))
    invalid_attendance_rows = int(len(attendance_df) - valid_attendance_count)

    enrollment_stats = compute_enrollment_stats(enrollment_df)
    monthly_attendance = compute_monthly_attendance(
        attendance_df,
        expected_daily_hours=expected_daily_hours,
    )
    school_summary = get_school_attendance_summary(monthly_attendance)
    lowest_schools = get_lowest_attendance_schools(monthly_attendance, top_n=top_n)

    out_dir = Path(output_dir)
    charts_dir = out_dir / "charts"
    report_path = out_dir / "final_report.md"

    enrollment_result = create_enrollment_report(enrollment_stats, output_dir=charts_dir)
    trend_chart_path = create_attendance_trend(monthly_attendance, output_dir=charts_dir)
    heatmap_chart_path = create_attendance_heatmap(monthly_attendance, output_dir=charts_dir)

    charts = {
        "enrollment_breakdown": enrollment_result["chart_path"],
        "attendance_trend": trend_chart_path,
        "attendance_heatmap": heatmap_chart_path,
    }
    metrics = {
        "enrollment": enrollment_stats,
        "monthly_attendance": monthly_attendance,
        "school_summary": school_summary,
        "lowest_schools": lowest_schools,
        "expected_daily_hours": expected_daily_hours,
        "top_n": top_n,
        "invalid_attendance_rows": invalid_attendance_rows,
        "data_note": data_note,
    }

    saved_report = generate_insight_report(charts, metrics, output_path=report_path)
    return {"report": saved_report, **charts}


def build_parser() -> argparse.ArgumentParser:
    """Create the command-line argument parser."""
    parser = argparse.ArgumentParser(
        description=(
            "Generate student enrollment and attendance insights, charts, "
            "and final_report.md from cleaned CSV files."
        )
    )
    parser.add_argument(
        "--enrollment",
        type=Path,
        default=DEFAULT_ENROLLMENT_PATH,
        help="Path to cleaned_enrollment.csv",
    )
    parser.add_argument(
        "--attendance",
        type=Path,
        default=DEFAULT_ATTENDANCE_PATH,
        help="Path to cleaned_attendance.csv",
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=DEFAULT_OUTPUT_DIR,
        help="Directory where final_report.md and charts/ will be saved",
    )
    parser.add_argument(
        "--expected-hours",
        type=float,
        default=DEFAULT_EXPECTED_DAILY_HOURS,
        help="Expected daily attended hours used to compute attendance rate (default: 8.0)",
    )
    parser.add_argument(
        "--top-n",
        type=int,
        default=3,
        help="Number of lowest-attendance schools to list in the summary table (default: 3)",
    )
    parser.add_argument(
        "--data-note",
        type=str,
        default=None,
        help="Optional note banner displayed at the top of final_report.md",
    )
    return parser


def main(argv: Optional[Sequence[str]] = None) -> int:
    """Parse CLI arguments and run the EDA & Visualization pipeline."""
    args = build_parser().parse_args(argv)
    try:
        outputs = run_pipeline(
            enrollment_path=args.enrollment,
            attendance_path=args.attendance,
            output_dir=args.output_dir,
            expected_daily_hours=args.expected_hours,
            top_n=args.top_n,
            data_note=args.data_note,
        )
    except (FileNotFoundError, ValueError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1

    print("EDA & Visualization report generated successfully:")
    for label, path in outputs.items():
        print(f"  - {label}: {path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
